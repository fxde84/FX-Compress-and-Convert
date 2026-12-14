"""Check the Windows AVIF input path with color, alpha, and grayscale samples."""

from pathlib import Path
import zipfile

from PIL import Image
from playwright.sync_api import expect

from desktop_comparison import byte_label, canvas_matches
from desktop_proof import check_rendered_image, ready
from resize_cli import invoke, write_json


def sample(cli, folder, name, image):
    png = folder.parent / (name + ".png")
    image.save(png)
    path = folder / (name + ".AVIF")
    assert invoke(cli, "run", png, path)["verified"]
    return path


def check_comparison(page, button, reference, source_bytes, output_bytes=None):
    button.click()
    expect(page.locator("#compare-images")).to_be_visible(timeout=30000)
    expect(page.locator("#compare-before-bytes")).to_have_text(byte_label(source_bytes))
    expect(page.locator("#compare-after-size")).to_have_text(f"{reference.width} × {reference.height} px")
    for side in ("before", "after"):
        canvas_matches(page.locator("#compare-" + side), reference)
    after = page.locator("#compare-after-bytes")
    if output_bytes is not None:
        expect(after).to_have_text(byte_label(output_bytes))
    else:
        expect(after).to_contain_text("Byte")
    shown_bytes = after.inner_text()
    page.locator("#compare-close").click()
    return shown_bytes


def exercise(page, app, cli, root, *, native_files, choose, preview, source_rows):
    root.mkdir()
    folder = root / "Bilder"
    folder.mkdir()
    color = Image.new("RGBA", (16, 12))
    color.paste((224, 40, 96, 255), (1, 1, 8, 11))
    color.paste((20, 200, 190, 128), (8, 2, 15, 10))
    gray = Image.new("L", (16, 12), 72)
    gray.paste(192, (2, 3, 10, 8))
    alpha = sample(cli, folder, "Farbe", color)
    monochrome = sample(cli, folder, "Grau", gray)
    png = root / "Farbe.png"
    originals = {path: path.read_bytes() for path in (alpha, monochrome)}
    # A ZIP named like its sole root folder would strip that folder.
    archive = root / "Fotos.zip"
    members = ["Album/" + path.name for path in originals]
    with zipfile.ZipFile(archive, "w") as package:
        for path, member in zip(originals, members, strict=True):
            package.write(path, member)

    language = page.locator("#language")
    language.select_option("en")
    page.get_by_role("button", name="Open files or ZIP", exact=True).click()
    native_files("windows_choose_files.ps1", app.pid, alpha)
    expect(page.locator("#selected-files")).to_contain_text("1 image selected")
    language.select_option("de")
    native_files("windows_drop.ps1", app.pid, png)
    expect(page.locator("#selected-files")).to_have_text("2 Bilder ausgewählt")
    page.locator("#source-format").select_option("avif")
    source_rows(page, [alpha])
    expect(page.locator('.variant-source-format[value="avif"]').first).to_be_attached()
    page.locator("#recipe").select_option("webp")
    output = root / "Einzeln"
    page.locator("#output").fill(str(output))
    preview(page)
    expect(page.locator("#rows .dest")).to_have_count(1)
    check_comparison(page, page.locator("#rows .trial-open"), color, len(originals[alpha]))
    page.locator("#run").click()
    expect(page.locator("#summary")).to_contain_text("1 geschrieben", timeout=30000)
    check_comparison(page, page.locator("#rows .compare-open"), color, len(originals[alpha]))
    page.locator("#reset").click()

    native_files("windows_drop.ps1", app.pid, png)
    expect(page.locator("#selected-files")).to_have_text("1 Bild ausgewählt")
    avif_recipe = root / "AVIF-Ausgabe.json"
    write_json(avif_recipe, {"schema_version": 1, "outputs": [{"format": "avif"}]})
    avif_output = root / "AVIF-Ausgabe"
    exported = avif_output / "Farbe.avif"
    choose(page, avif_recipe, avif_output)
    planned_size = check_comparison(page, page.locator("#rows .trial-open"), color, png.stat().st_size)
    assert not exported.exists()
    page.locator("#run").click()
    expect(page.locator("#summary")).to_contain_text("1 geschrieben", timeout=30000)
    with exported.open("rb") as stream:
        assert stream.read(12)[4:] == b"ftypavif"
    exported_bytes = exported.stat().st_size
    assert planned_size == byte_label(exported_bytes)
    check_comparison(page, page.locator("#rows .compare-open"), color, png.stat().st_size, exported_bytes)
    page.locator("#reset").click()

    page.locator("#source").fill(str(folder))
    source_rows(page, list(originals))
    page.locator("#source").fill(str(archive))
    source_rows(page, members, archive=archive)
    recipe = root / "AVIF.json"
    write_json(recipe, {"schema_version": 1, "preserve_folders": True, "outputs": [
        {"label": "PNG", "format": "png", "folder": "PNG", "when": {"source_formats": ["avif"]}},
        {"label": "Original", "copy_original": True, "folder": "Master"},
    ]})
    output = root / "Stapel"
    choose(page, recipe, output)
    expect(page.locator("#rows .dest")).to_have_count(4)
    page.locator("#run").click()
    expect(page.locator("#summary")).to_contain_text("4 geschrieben", timeout=30000)
    page.locator("#proof-open").click()
    ready(page)
    cards = page.locator("#proof-grid .proof-card")
    expect(cards).to_have_count(4)
    references = {"Farbe": color, "Grau": gray.convert("RGBA")}
    for card in cards.all():
        expect(card).to_have_attribute("data-status", "present")
        path = Path(card.get_attribute("data-destination"))
        reference = references[path.stem]
        check_rendered_image(card.locator("img.proof-image"), reference)
        if path.suffix.lower() == ".avif":
            original_bytes = len(originals[alpha if path.stem == alpha.stem else monochrome])
            check_comparison(page, card.locator(".proof-compare"), reference, original_bytes, original_bytes)
    page.locator("#proof-close").click()
    for path, original in originals.items():
        assert path.read_bytes() == original
        assert (output / "Master" / "Album" / path.name).read_bytes() == original
    page.locator("#reset").click()
    print("Windows: AVIF-Dateiauswahl, Filter, Bildvergleich, Ordner, ZIP und Prüfbogen geprüft.", flush=True)
