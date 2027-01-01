"""Verify final encoded byte limits through CLI recipes, saved plans and MCP."""
import hashlib
import subprocess
import sys
import tempfile
import time
import zipfile
from pathlib import Path

from PIL import Image

from mcp_client import McpClient
from resize_cli import color_pattern, invoke, write_json


def sources(root):
    folder = root / "Album"
    folder.mkdir(parents=True)
    photo = folder / "Motiv.png"
    color_pattern((240, 160)).save(photo)
    archive = root / "Album.zip"
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(photo, "Motiv.png")
    return folder, archive


def recipe_for(outputs):
    return {"schema_version": 1, "preserve_folders": False, "outputs": outputs}


def cli_recipe(cli, root, recipe, src, dest):
    path = root / "Rezept.json"
    write_json(path, recipe)
    plan = invoke(cli, "plan", "--recipe", path, "--input", src, "--output", dest)
    assert not dest.exists()
    saved = root / "Plan.json"
    write_json(saved, plan)
    return invoke(cli, "run", "--plan", saved)


def cancel_search(server, root):
    from mcp_jobs import finished

    photo = root / "input.png"
    Image.effect_noise((640, 640), 80).convert("RGB").save(photo)
    before = photo.read_bytes()
    target = root / "cancel"
    target.mkdir()
    recipe = recipe_for([{"copy_original": True, "folder": "kept"},
                         {"format": "avif", "quality": 82, "max_bytes": 1}])
    with McpClient([server, "--source-root", root, "--output-root", target]) as client:
        plan = client.call("plan_job", {"recipe": recipe, "files": [photo.name], "output": "test"})
        job = client.call("run_job", {"plan_id": plan["plan_id"]})
        key = {"job_id": job["job_id"]}
        deadline = time.monotonic() + 30
        while client.call("get_job_status", key)["completed_outputs"] == 0:
            assert time.monotonic() < deadline
            time.sleep(0.01)
        client.call("cancel_job", key)
        assert finished(client, key["job_id"])["status"] == "cancelled"
        report = client.call("get_report", key)["report"]
        first, active = report["outputs"]
        assert report["status"] == active["status"] == "cancelled", report
        assert Path(first["plan"]["destination"]).read_bytes() == before == photo.read_bytes()
        assert not Path(active["plan"]["destination"]).exists()


def compare_interfaces(cli, server, root):
    from mcp_jobs import finished

    folder, archive = sources(root)
    master_sha = hashlib.sha256((folder / "Motiv.png").read_bytes()).digest()
    outputs = [{"format": fmt, "folder": fmt, "quality": 55,
                "resize": {"size": {"mode": "width", "width": 120}}} for fmt in ("jpg", "webp", "avif")]
    outputs.append({"format": "avif", "folder": "Klein", "quality": 55,
                    "resize": {"size": {"mode": "width", "width": 60}}})
    reference = cli_recipe(cli, root, recipe_for(outputs), folder, root / "Referenz")
    limited = [dict(v, quality=95, min_quality=20, max_bytes=row["output_bytes"])
               for v, row in zip(outputs, reference["outputs"], strict=True)]
    limited.append({"folder": "Zu-klein", "format": "jpg", "max_bytes": 1})
    limited.append({"folder": "AVIF-zu-klein", "format": "avif", "quality": 85, "max_bytes": 1})
    recipe = recipe_for(limited)
    target = root / "MCP"
    target.mkdir()
    baseline = {}
    with McpClient([server, "--source-root", root, "--output-root", target]) as client:
        caps = client.call("get_capabilities", {})["core"]["output_size_limit"]
        assert "avif" in caps["output_formats"] and caps["min_quality_default"]["avif"] == 0
        assert "avif" in caps["explicit_quality_required"]
        for src in (folder, archive):
            name = "ZIP" if src == archive else "Ordner"
            direct = root / ("CLI-" + name)
            cli_report = cli_recipe(cli, root, recipe, src, direct)
            job = client.call("plan_job", {"recipe": recipe, "input": src.name, "output": name})
            planned = job["plan"]["inputs"][0]["outputs"]
            assert [v["max_bytes"] for v in planned] == [v["max_bytes"] for v in limited]
            assert not (target / name).exists()
            job_id = client.call("run_job", {"plan_id": job["plan_id"]})["job_id"]
            assert finished(client, job_id)["status"] == "completed"
            mcp_report = client.call("get_report", {"job_id": job_id})["report"]
            for dest, report in [(direct, cli_report), (target / name, mcp_report)]:
                assert len(report["outputs"]) == len(limited)
                size = 0
                for spec, row in zip(limited, report["outputs"], strict=True):
                    path = Path(row["plan"]["destination"])
                    assert path.parent == dest / spec["folder"]
                    result = row["byte_limit"]
                    assert result["max_bytes"] == spec["max_bytes"]
                    assert result["min_quality"] == row["plan"]["min_quality"] == spec.get(
                        "min_quality", int(spec["format"] == "jpg"))
                    assert result["max_quality"] == row["plan"]["quality"] == spec.get("quality", 100)
                    assert 1 <= result["tested"] <= 8
                    if spec["max_bytes"] == 1:
                        assert row["reason"] == "byte_limit_unmet" and row["status"] == "skipped"
                        assert result["smallest_bytes"] > 1 and not path.exists()
                        assert not row["verified"] and result.get("selected_quality") is None
                        continue
                    quality = result["selected_quality"]
                    data = path.read_bytes()
                    assert row["verified"] and len(data) == row["output_bytes"] <= spec["max_bytes"]
                    assert 20 <= quality < 95 and result["tested"] >= 2
                    with Image.open(path) as image:
                        image.load()
                        width = spec["resize"]["size"]["width"]
                        assert image.size == (width, width * 2 // 3)
                    key = spec["folder"]
                    if key not in baseline:
                        # Encode independently at the reported quality using the ordinary fixed-quality path.
                        fixed = dict(spec, quality=quality)
                        del fixed["max_bytes"], fixed["min_quality"]
                        one, = cli_recipe(cli, root, recipe_for([fixed]), folder, root / ("Q-" + key))["outputs"]
                        baseline[key] = Path(one["plan"]["destination"]).read_bytes(), result
                    assert (data, result) == baseline[key]
                    size += len(data)
                assert report["size_totals"]["output_bytes"] == size
    assert hashlib.sha256((folder / "Motiv.png").read_bytes()).digest() == master_sha


def exact_boundary(cli, root, fmt):
    from icc_resize_cli import make_profile
    from metadata_resize_cli import camera, save_source

    # Vary a retained XMP property to construct an actual 500,000-byte file
    # irrespective of codec version. WebP pads RIFF chunks to even lengths,
    # so move its limit down by one byte instead of changing the payload.
    folder = root / "XMP"
    folder.mkdir(parents=True)
    photo = folder / "Metadaten.png"
    image = color_pattern((24, 16))
    profile = exif = None
    if fmt == "avif":
        profile, _ = make_profile(False)
        exif = camera(1)
        alpha = bytes(i % 256 for i in range(image.width * image.height))
        image.putalpha(Image.frombytes("L", image.size, alpha))
    spec = {"format": fmt, "quality": 80, "resize": {
        "size": {"mode": "percent", "percent": 100}, "metadata": {"xmp": True, "exif": fmt == "avif"}}}

    def save(padding):
        xmp = ('<r:RDF xmlns:r="http://www.w3.org/1999/02/22-rdf-syntax-ns#">'
               '<r:Description r:about="" xmlns:t="urn:byte-limit"><t:text>'
               + "x" * padding + '</t:text></r:Description></r:RDF>')
        save_source(photo, image, xmp=xmp.encode(), compressed=True, exif=exif, icc=profile)

    padding = 495000
    for i in range(4):
        save(padding)
        row, = cli_recipe(cli, root, recipe_for([spec]), folder, root / f"Messung-{i}")["outputs"]
        delta = 500000 - row["output_bytes"]
        if delta == 0:
            break
        padding += delta
    else:
        raise AssertionError(f"Could not construct exact {fmt} boundary")
    spec.update(min_quality=80, max_bytes=500000)
    for extra in (0, 1):
        if fmt == "webp":
            spec["max_bytes"] = 500000 - extra
        else:
            save(padding + extra)
        row, = cli_recipe(cli, root, recipe_for([spec]), folder, root / f"Grenze-{extra}")["outputs"]
        path = Path(row["plan"]["destination"])
        assert row["byte_limit"]["smallest_bytes"] == spec["max_bytes"] + extra, (fmt, row["byte_limit"])
        if extra:
            assert row["reason"] == "byte_limit_unmet" and not path.exists()
        else:
            assert row["verified"] and path.stat().st_size == 500000
            with Image.open(path) as image_out:
                assert image_out.size == image.size
                if fmt == "avif":
                    assert b"x" * padding in image_out.info["xmp"]
                    assert image_out.info["icc_profile"] == profile
                    assert image_out.getexif()[315] == "FX"
                    assert image_out.getchannel("A").tobytes() == image.getchannel("A").tobytes()


def validate_options(cli, root):
    recipe = root / "ungueltig.json"
    dest = root / "ungueltig"
    for spec in ({"format": "jpg", "max_bytes": 0}, {"format": "png", "max_bytes": 1000},
                 {"format": "jpg", "max_bytes": 1000, "min_quality": 0},
                 {"format": "webp", "max_bytes": 1000, "min_quality": 81, "quality": 80},
                 {"format": "avif", "max_bytes": 1000},
                 {"format": "avif", "max_bytes": 1000, "min_quality": 0},
                 {"format": "avif", "max_bytes": 1000, "min_quality": 81, "quality": 80},
                 {"format": "avif", "max_bytes": 1000, "quality": 101},
                 {"format": "avif", "max_bytes": 0, "quality": 60},
                 {"format": "avif", "quality": 80, "min_quality": 50},
                 {"format": "jpg", "min_quality": 80}, {"copy_original": True, "max_bytes": 1000}):
        write_json(recipe, recipe_for([spec]))
        args = [cli, "plan", "--recipe", recipe, "--input", root / "Album", "--output", dest]
        assert subprocess.run(args, capture_output=True).returncode != 0 and not dest.exists(), spec


def original_avif_job(cli, root):
    from resize_cli import job

    source = root / "Original.avif"
    invoke(cli, "run", root / "Album" / "Motiv.png", source)
    before = source.read_bytes()
    jobfile = root / "AVIF-Auftrag.json"
    target = root / "Export.avif"
    spec = {"destination": str(target), "max_bytes": 1000000}
    write_json(jobfile, job((str(source), [spec])))
    blocked = invoke(cli, "run", "--job", jobfile, code=1)
    assert "AVIF-Dateigrößenlimit" in str(blocked) and not target.exists()
    for quality in (0, 100):
        spec.update(quality=quality, destination=str(root / f"Export-{quality}.avif"))
        write_json(jobfile, job((str(source), [spec])))
        row, = invoke(cli, "run", "--job", jobfile)["outputs"]
        assert row["verified"] and row["compression"]["mode"] == "lossy"
        assert row["byte_limit"]["selected_quality"] == quality
        assert row["byte_limit"]["min_quality"] == 0
        assert row["byte_limit"]["tested"] == 1
        fixed = root / f"Fest-{quality}.avif"
        invoke(cli, "run", source, fixed, "--avif-lossy", str(quality))
        assert fixed.read_bytes() == Path(spec["destination"]).read_bytes()

    spec.update(destination=str(source), max_bytes=1, min_quality=35)
    replacement = job((str(source), [spec]))
    replacement["inputs"][0]["original_action"] = "replace"
    write_json(jobfile, replacement)
    report = invoke(cli, "run", "--job", jobfile, code=1)
    assert report["status"] == "partial" and report["outputs"][0]["reason"] == "byte_limit_unmet"
    assert report["original_actions"][0]["status"] == "retained"
    assert source.read_bytes() == before


def original_webp_job(cli, root):
    from metadata_resize_cli import camera, packet, save_source
    from resize_cli import job

    source = root / "Portrait.webp"
    save_source(source, color_pattern((48, 32)), camera(6), packet(6, 48, 32))
    digest = hashlib.sha256(source.read_bytes()).digest()
    jobfile = root / "Bildauftrag.json"
    target = root / "Portrait-Export.webp"
    settings = {"destination": str(target), "max_bytes": 12000, "quality": 83, "min_quality": 83}
    write_json(jobfile, job((str(source), [settings])))
    plan = invoke(cli, "plan", "--job", jobfile)
    row, = plan["inputs"][0]["outputs"]
    assert row["resize"]["metadata_output"] == {"exif": True, "xmp": True}
    saved = root / "Portrait-Plan.json"
    write_json(saved, plan)
    output, = invoke(cli, "run", "--plan", saved)["outputs"]
    assert output["verified"] and output["output_bytes"] == target.stat().st_size <= 12000
    assert output["byte_limit"]["selected_quality"] == 83
    with Image.open(target) as image:
        assert image.size == (32, 48) and image.getexif()[274] == 1
        assert image.getexif()[315] == "FX" and b"Flo" in image.info["xmp"]

    replacement = job((str(source), [{"destination": str(source), "max_bytes": 1}]))
    replacement["inputs"][0]["original_action"] = "replace"
    write_json(jobfile, replacement)
    report = invoke(cli, "run", "--job", jobfile, code=1)
    assert report["status"] == "partial" and report["outputs"][0]["reason"] == "byte_limit_unmet"
    assert report["original_actions"][0]["status"] == "retained"
    assert hashlib.sha256(source.read_bytes()).digest() == digest


if __name__ == "__main__":
    cli, server = (Path(arg).resolve() for arg in sys.argv[1:])
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp).resolve()
        compare_interfaces(cli, server, root)
        cancel_search(server, root)
        for fmt in ("jpg", "webp", "avif"):
            exact_boundary(cli, root / fmt, fmt)
        validate_options(cli, root)
        original_webp_job(cli, root)
        original_avif_job(cli, root)
    print("JPEG/WebP/AVIF folder and ZIP via MCP/CLI, fixed-quality bytes, retained metadata and exact 500,000/500,001-byte boundary verified.")
