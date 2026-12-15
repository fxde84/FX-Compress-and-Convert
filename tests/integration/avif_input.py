"""Independent AVIF inputs, display transforms, rejection cases and CLI/MCP parity."""
import sys
import tempfile
import zipfile
from pathlib import Path

import imagecodecs
import numpy as np
from PIL import AvifImagePlugin, Image, ImageOps

from exif_resize_cli import LAYOUT, reference
from icc_resize_cli import make_profile
from mcp_client import McpClient
from mcp_jobs import finished, rejected
from metadata_resize_cli import camera, packet
from resize_cli import invoke, job, target, write_json


def orientations(cli, root):
    image = reference(LAYOUT[1], 16)
    profile, _ = make_profile()
    for orientation, layout in LAYOUT.items():
        src = root / f"camera-{orientation}.avif"
        image.save(src, quality=100, subsampling="4:4:4", icc_profile=profile,
                   exif=camera(orientation).tobytes(), xmp=packet(orientation, 48, 32))
        original = src.read_bytes()
        with Image.open(src) as decoded:
            expected = np.asarray(ImageOps.exif_transpose(decoded).convert("RGB"), dtype=int)
        # The six labelled patches establish the correct display orientation
        # independently of the decoder's interpretation of EXIF and irot/imir.
        delta = np.abs(expected - np.asarray(reference(layout, 16), dtype=int))
        assert delta[8::16, 8::16].max() <= 3
        dest = src.with_suffix(".png")
        spec = target(dest.name, "percent", percent=100)
        spec["resize"]["metadata"] = {"exif": True, "xmp": True}
        path, saved = root / "job.json", root / "plan.json"
        write_json(path, job((src.name, [spec])))
        plan = invoke(cli, "plan", "--job", path)
        assert plan["inputs"][0]["outputs"][0]["resize"]["avif_container_orientation"]
        write_json(saved, plan)
        assert not dest.exists()
        report = invoke(cli, "run", "--plan", saved)
        assert report["outputs"][0]["verified"] and src.read_bytes() == original
        with Image.open(dest) as result:
            assert np.abs(np.asarray(result.convert("RGB"), dtype=int) - expected).max() <= 2
            assert result.info["icc_profile"] == profile
            assert result.getexif().get(274, 1) == 1 and result.getexif()[271] == "Reference Camera"
            assert "Flo" in result.info["XML:com.adobe.xmp"]


def ranges(cli, root):
    image = Image.open(Path(__file__).resolve().parents[1] / "fixtures" / "avif-astronaut.png")
    for value_range in ("full", "limited"):
        for subsampling in ("4:4:4", "4:2:0"):
            src = root / (value_range + subsampling.replace(":", "") + ".avif")
            image.save(src, quality=85, range=value_range, subsampling=subsampling)
            dest = src.with_suffix(".png")
            invoke(cli, "run", src, dest)
            with Image.open(src) as ref, Image.open(dest) as actual:
                diff = np.abs(np.array(ref.convert("RGB"), dtype=int) - np.array(actual.convert("RGB"), dtype=int))
                print(src.name, "max", diff.max(), "mean", round(float(diff.mean()), 3))
                assert diff.max() <= 3 and diff.mean() < 1


def rejections(cli, root):
    image = reference(LAYOUT[1], 16)
    path = root / "invalid.avif"
    dest = root / "invalid.png"

    def reject(data, message):
        path.write_bytes(data)
        error = invoke(cli, "run", path, dest, code=1)["message"]
        assert message in error and not dest.exists(), (message, error)

    image.save(path, save_all=True, append_images=[image.transpose(Image.Transpose.FLIP_LEFT_RIGHT)], duration=80)
    reject(path.read_bytes(), "Animation")
    image.save(path)
    data = path.read_bytes()
    nclx = data.index(b"nclx") + 4
    for transfer in (16, 18):
        reject(data[:nclx+2] + transfer.to_bytes(2, "big") + data[nclx+4:], "HDR")
    reject(data[:nclx] + b"\x00\x02\x00\x02" + data[nclx+4:], "sRGB")
    reject(data[:nclx+4] + b"\x00\x0e" + data[nclx+6:], "Farbmatrix")
    ispe = data.index(b"ispe") + 8
    reject(data[:ispe] + (32768).to_bytes(4, "big") * 2 + data[ispe+8:], "AVIF")
    reject(data[:-32], "AVIF")
    for depth in (10, 12):
        deep = np.array(image, dtype=np.uint16) << (depth - 8)
        reject(imagecodecs.avif_encode(deep, bitspersample=depth, speed=8), "8 Bit")
    image.save(path, icc_profile=b"broken")
    reject(path.read_bytes(), "ICC")


def batch(cli, server, root):
    folder, archive, out = root / "Album", root / "Album.zip", root / "MCP"
    folder.mkdir()
    out.mkdir()
    src = folder / "Foto.AVIF"
    image = reference(LAYOUT[1], 16).convert("RGBA")
    image.putalpha(Image.linear_gradient("L").resize(image.size))
    image.save(src, quality=95, subsampling="4:4:4", exif=camera(6).tobytes())
    original = src.read_bytes()
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(src, src.name)
    rules = {"schema_version": 1, "outputs": [
        {"folder": "Master", "copy_original": True},
        {"folder": "Original", "format": "png", "when": {"source_formats": ["avif"],
         "min_width": 32, "min_height": 48, "transparency": "transparent"}},
        {"folder": "Klein", "format": "webp", "resize": {"size": {"mode": "width", "width": 16}}},
    ]}
    path = root / "recipe.json"
    write_json(path, rules)
    blocked = root / "blocked"
    refused = invoke(cli, "run", "--recipe", path, "--input", archive, "--output", blocked,
                     "--ram-mib", "1", code=1)
    assert "RAM" in refused["message"] and not blocked.exists()
    baseline = {}
    with McpClient([server, "--source-root", root, "--output-root", out]) as client:
        caps = client.call("get_capabilities", {})
        assert "avif" in caps["core"]["resize"]["source_formats"]
        assert not caps["core"]["resize"]["avif"]["output_only"]
        info, = client.call("check_images", {"files": ["Album/Foto.AVIF"]})["images"]
        assert (info["format"], info["width"], info["height"], info["color_type"]) == ("avif", 32, 48, "Rgba")
        for source in (folder, archive):
            dest = root / ("CLI-" + source.name)
            args = ["--recipe", path, "--input", source, "--output", dest]
            report = invoke(cli, "run", *args)
            assert report["status"] == "completed" and len(report["outputs"]) == 3
            plan = client.call("plan_job", {"recipe": rules, "input": source.name, "output": dest.name})
            ident = client.call("run_job", {"plan_id": plan["plan_id"]})["job_id"]
            assert finished(client, ident)["status"] == "completed"
            for row in report["outputs"]:
                file = Path(row["plan"]["destination"])
                key = file.relative_to(dest)
                contents = file.read_bytes()
                assert contents == (out / dest.name / key).read_bytes() == baseline.setdefault(key, contents)
                if key.parts[0] == "Master":
                    assert contents == original
                else:
                    with Image.open(file) as decoded:
                        assert decoded.size == ((32, 48) if key.parts[0] == "Original" else (16, 24))
                        if key.parts[0] == "Original":
                            with Image.open(src) as expected:
                                assert decoded.getchannel("A").tobytes() == ImageOps.exif_transpose(expected).getchannel("A").tobytes()
        rejected(client, "check_images", {"files": ["invalid.avif"]})
        wrong = root / "Falsch.heic"
        wrong.write_bytes(original)
        checked, = client.call("check_images", {"files": [wrong.name]})["images"]
        assert checked["format"] == "avif"
        heic = root / "still.heic"
        invoke(cli, "run", src, heic)
        disguised = root / "disguised.avif"
        disguised.write_bytes(heic.read_bytes())
        checked, = client.call("check_images", {"files": [disguised.name]})["images"]
        assert checked["format"] == "heic"
    assert src.read_bytes() == original


if __name__ == "__main__":
    # The production build uses libaom. Prefer a different AV1 decoder for reference pixels.
    if AvifImagePlugin.get_codec_version("dav1d"):
        AvifImagePlugin.DECODE_CODEC_CHOICE = "dav1d"
    cli, server = map(Path, sys.argv[1:])
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        orientations(cli, root)
        ranges(cli, root)
        rejections(cli, root)
        batch(cli, server, root)
    print("AVIF input, orientations, metadata, negative cases and CLI/MCP batches passed.")
