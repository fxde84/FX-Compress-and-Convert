"""Check the maximum lossless WebP workflow in the Windows WebView."""

from contextlib import contextmanager
import ctypes
from ctypes.wintypes import RECT
import json
from pathlib import Path
import re
import shutil

from PIL import Image, ImageDraw
from playwright.sync_api import expect

from desktop_preview_loading import pending_reply
from desktop_workspace import check_page_fits, visible_control
from png_cli import invoke
from webp_cli import MAX


CURRENT = Path(__file__).resolve().parents[2]


def save_json(path, outputs, **settings):
    path.write_text(json.dumps({"schema_version": 1, "outputs": outputs, **settings}), encoding="utf-8")


@contextmanager
def narrow_window(page, window):
    api = ctypes.windll.user32
    outer, client = RECT(), RECT()
    assert api.GetWindowRect(window, ctypes.byref(outer))
    assert api.GetClientRect(window, ctypes.byref(client))
    start_width, start_height = page.evaluate("() => [innerWidth, innerHeight]")
    width, height = outer.right - outer.left, outer.bottom - outer.top
    compact_width = width + round((760 - start_width) * client.right / start_width)
    compact_height = height + round((570 - start_height) * client.bottom / start_height)
    try:
        assert api.SetWindowPos(window, None, 0, 0, compact_width, compact_height, 0x0016)
        page.wait_for_function("() => innerWidth >= 740 && innerWidth <= 810 && innerHeight <= 620")
        check_page_fits(page)
        yield
    finally:
        assert api.SetWindowPos(window, None, 0, 0, width, height, 0x0016)
        page.wait_for_function("width => Math.abs(innerWidth - width) <= 2", arg=start_width)


def capture(page, screenshot, suffix):
    if screenshot:
        page.screenshot(path=str(screenshot.with_stem(screenshot.stem + "-" + suffix)))


def check_editor(page, process, root, editor_dialog, native_files, screenshot):
    page.locator("#recipe").select_option("webp")
    variant = page.locator(".editor-variant").first
    options = variant.locator(".variant-options")
    if options.get_attribute("open") is None:
        options.locator("summary").click()
    preset = variant.locator(".variant-preset")
    max_mode = preset.locator(f'option[value="{MAX}"]')
    output_format = variant.locator(".variant-format")
    quality = variant.locator(".variant-quality")
    limit = variant.locator(".variant-max-bytes")
    change = variant.locator(".variant-webp-change")
    expect(preset).to_have_value("fast")
    expect(max_mode).to_have_text("Maximal verlustfrei")
    preset.select_option(MAX)
    hint = variant.locator(".variant-webp-hint")
    expect(hint).to_contain_text("kleinere geprüfte Datei")
    preset.evaluate("select => select.closest('.help-field').scrollIntoView({block: 'start'})")
    visible_control(preset)
    visible_control(hint)
    assert preset.evaluate("""select => {
        const field = select.closest('.help-field');
        return field.getBoundingClientRect().width >= field.parentElement.clientWidth - 1;
    }""")
    capture(page, screenshot, "editor-de-hell")

    output_format.select_option("")
    expect(preset).to_have_value(MAX)
    expect(variant.locator(".variant-webp-hint")).to_contain_text("Wie Quelle")
    output_format.select_option("png")
    expect(preset).to_have_value("fast")
    expect(max_mode).to_have_attribute("disabled", "")
    expect(change).to_contain_text("auf Schnell gesetzt")
    output_format.select_option("webp")
    preset.select_option(MAX)
    quality.fill("100")
    expect(preset).to_have_value("fast")
    expect(max_mode).to_have_attribute("disabled", "")
    expect(change).to_contain_text("verlustfreie WebP-Ausgaben")
    quality.fill("")
    preset.select_option(MAX)
    limit.fill("1024")
    expect(preset).to_have_value("fast")
    expect(max_mode).to_have_attribute("disabled", "")
    limit.fill("")
    preset.select_option(MAX)
    variant.locator(".variant-action").select_option("copy_original")
    expect(preset).to_be_hidden()
    expect(variant.locator(".variant-hint")).to_contain_text("SHA-256")
    variant.locator(".variant-action").select_option("process")
    expect(preset).to_have_value(MAX)

    page.locator("#editor-add").click()
    page.locator("#editor-add").click()
    png, jpeg = [page.locator(".editor-variant").nth(index) for index in (1, 2)]
    expect(png.locator(".variant-format")).to_have_value("png")
    jpeg.locator(".variant-format").select_option("jpg")
    jpeg.locator(".variant-options > summary").click()
    jpeg.locator(".variant-quality").fill("82")
    saved = root / "Saved recipe.json"
    editor_dialog(page, process, "editor-save", saved)
    outputs = json.loads(saved.read_bytes())["outputs"]
    assert [output["format"] for output in outputs] == ["webp", "png", "jpg"], outputs
    assert outputs[0]["preset"] == MAX and all("preset" not in v for v in outputs[1:])
    editor_dialog(page, process, "editor-open", saved)
    expect(preset).to_have_value(MAX)
    for other in (png, jpeg):
        expect(other.locator(f'.variant-preset option[value="{MAX}"]')).to_have_attribute("disabled", "")

    page.locator("#language").select_option("en")
    expect(max_mode).to_have_text("Maximum lossless")
    expect(variant.locator(".variant-webp-hint")).to_contain_text("smaller verified file")
    invalid = root / "Incompatible.json"
    for fields, message in [
        ({"format": "webp", "quality": 100}, "Maximum lossless requires WebP"),
        ({"format": "webp", "max_bytes": 100}, "Maximum lossless requires WebP"),
        ({"format": "png"}, "Maximum lossless requires WebP"),
        ({"copy_original": True}, "An original copy does not allow changes"),
    ]:
        save_json(invalid, [{"preset": MAX, **fields}])
        button = page.locator("#editor-open")
        button.click()
        native_files("windows_choose_files.ps1", process.pid, invalid)
        expect(button).to_be_enabled()
        expect(page.locator("#editor-file-status")).to_contain_text(message)
        expect(preset).to_have_value(MAX)

    mixed = root / "Mixed"
    mixed.mkdir()
    Image.new("RGB", (72, 48), "teal").save(mixed / "Mixed.png")
    rows = plan(page, mixed, root / "Mixed export", saved)
    expect(rows).to_have_count(3)
    expect(rows.locator(".webp-preset")).to_have_count(1)
    export(page)
    expect(rows.locator(".webp-selection")).to_have_count(1)
    expect(rows.locator(".output-status")).to_have_text(["Written", "Written", "Written"])

    inherited = root / "Inherit source format.json"
    save_json(inherited, [{}])
    sources = root / "Inherited"
    sources.mkdir()
    Image.new("RGB", (32, 24), "teal").save(sources / "Input.webp", quality=60)
    page.locator("#source").fill(str(sources))
    expect(page.locator("#source-rows tr")).to_have_count(1)
    editor_dialog(page, process, "editor-open", inherited)
    expect(output_format).to_have_value("")
    preset.select_option(MAX)
    expect(variant.locator(".variant-webp-hint")).to_contain_text("every output must be WebP")
    page.locator("#preview").click()
    expect(page.locator("#run")).to_be_enabled()
    expect(page.locator("#rows .webp-preset")).to_have_text("Maximum lossless")


def plan(page, sources, output, recipe):
    page.locator("#source").fill(str(sources))
    page.locator("#recipe").select_option("custom")
    page.locator("#file").fill(str(recipe))
    page.locator("#output").fill(str(output))
    page.locator("#preview").click()
    expect(page.locator("#run")).to_be_enabled(timeout=30000)
    return page.locator("#rows tr")


def ready(page):
    expect(page.locator("#compare-status")).to_have_attribute("data-state", "ready", timeout=60000)


def output_row(rows, name):
    return rows.filter(has=rows.page.locator(".dest").filter(has_text=re.compile("^" + re.escape(name) + "$")))


def export(page):
    page.locator("#run").click()
    expect(page.locator("#view-title")).to_have_text("Export result", timeout=60000)


def check_outcomes(page, cli, root, screenshot):
    sources = root / "Sources"
    sources.mkdir()
    target = root / "Export"
    target.mkdir()
    reference = root / "CLI"
    reference.mkdir()
    source = sources / "Savings.png"
    shutil.copyfile(CURRENT / "docs/screenshots/bilder-dunkel.png", source)
    maximum = invoke(cli, "run", source, reference / "Savings.webp", "--preset", MAX)
    thorough = invoke(cli, "run", source, reference / "Thorough.webp", "--preset", "thorough")
    saved = thorough["output_bytes"] - maximum["output_bytes"]
    assert saved > 0 and saved == maximum["webp_selection"]["saved_vs_thorough_bytes"]
    shutil.copyfile(reference / "Savings.webp", sources / "Keep.webp")
    shutil.copyfile(CURRENT / "tests/fixtures/avif-astronaut.png", sources / "No gain.png")
    Image.new("RGB", (4, 4), "teal").save(sources / "Tie.png")
    Image.new("RGB", (32, 24), "teal").save(sources / "Lossy.webp", quality=60)
    shutil.copyfile(sources / "Tie.png", sources / "Occupied.png")
    (target / "Occupied.webp").write_bytes(b"already here")
    recipe = root / "Compare.json"
    save_json(recipe, [{"format": "webp", "preset": MAX}])
    rows = plan(page, sources, target, recipe)
    expect(rows).to_have_count(6)
    expect(rows.locator(".webp-preset").first).to_have_text("Maximum lossless")
    positive = f"{saved:,} bytes smaller than Thorough"
    messages = {
        "Savings.webp": positive,
        "Keep.webp": "No smaller file found · Image data kept",
        "No gain.webp": "No additional savings",
        "Tie.webp": "Same size · Thorough kept",
        "Lossy.webp": "Already lossy WebP · Image data reused",
    }
    for dest, message in messages.items():
        output_row(rows, dest).locator(".trial-open").click()
        ready(page)
        expect(page.locator("#compare-webp")).to_contain_text(message)
        if dest == "Savings.webp":
            expect(page.locator("#compare-after-bytes")).to_have_text(f"{maximum['output_bytes']:,} bytes")
            expect(page.locator("#compare-difference")).to_contain_text("saved")
            expect(page.locator("#compare-difference")).not_to_contain_text("Thorough")
            visible_control(page.locator("#compare-close"))
            capture(page, screenshot, "vorvergleich-en-dunkel")
        page.locator("#compare-close").click()
        expect(page.locator("#compare-webp")).to_be_hidden()
        expect(page.locator("#compare-webp")).to_be_empty()
    occupied = output_row(rows, "Occupied.webp")
    export(page)
    for dest, message in messages.items():
        expect(output_row(rows, dest).locator(".webp-selection")).to_contain_text(message)
        assert (target / dest).is_file()
    expect(occupied.locator(".output-status")).to_contain_text("Skipped")
    expect(occupied.locator(".webp-selection")).to_have_count(0)
    assert (target / "Occupied.webp").read_bytes() == b"already here"
    assert (target / "Savings.webp").read_bytes() == (reference / "Savings.webp").read_bytes()
    for name in ("Keep.webp", "Lossy.webp"):
        assert (target / name).read_bytes() == (sources / name).read_bytes()
    result = output_row(rows, "Savings.webp")
    expect(result.locator(".size-change")).to_contain_text("saved")
    result.locator(".compare-open").click()
    ready(page)
    expect(page.locator("#compare-webp")).to_contain_text(positive)
    page.locator("#compare-close").click()
    result.evaluate("row => row.scrollIntoView({block: 'center'})")
    expect(result.locator(".webp-selection")).to_be_in_viewport()
    capture(page, screenshot, "ergebnis-en-dunkel")

    skip_sources = root / "Skip"
    skip_sources.mkdir()
    shutil.copyfile(sources / "Tie.png", skip_sources / "Larger.png")
    save_json(recipe, [{"format": "webp", "preset": MAX, "skip_if_larger": True}],
              copyright={"value": "A long copyright notice added to the generated WebP " * 4})
    skip_target = root / "Skip export"
    rows = plan(page, skip_sources, skip_target, recipe)
    rows.locator(".trial-open").click()
    expect(page.locator("#compare-status")).to_have_attribute("data-state", "skipped")
    expect(page.locator("#compare-status")).to_contain_text("The recipe skips it")
    expect(page.locator("#compare-webp")).to_be_hidden()
    page.locator("#compare-close").click()
    export(page)
    expect(rows.locator(".output-status")).to_contain_text("Skipped")
    expect(rows.locator(".size-candidate")).to_be_visible()
    expect(rows.locator(".webp-selection")).to_contain_text("WebP trial")
    expect(rows.locator(".size-output")).to_have_count(0)
    assert not (skip_target / "Larger.webp").exists()


def check_delayed(page, cli, root, screenshot):
    folder = root / "Large"
    folder.mkdir()
    image = Image.new("RGB", (3600, 2400), "teal")
    drawing = ImageDraw.Draw(image)
    for offset in range(0, 3600, 36):
        drawing.line((offset, 0, 3600 - offset, 2400), fill=(offset % 255, 180, 130), width=3)
    source = folder / "Large.png"
    image.save(source)
    recipe = root / "Large.json"
    save_json(recipe, [{"format": "webp", "preset": MAX}])
    page.locator("#language").select_option("de")
    rows = plan(page, folder, root / "Large output", recipe)
    trial = rows.locator(".trial-open")
    status = page.locator("#compare-status")
    label = page.locator("#compare-webp")
    with pending_reply(page, "measure_preview_variant", trial):
        expect(status).to_have_attribute("data-state", "loading-after")
        expect(status).to_contain_text("verlustfreien WebP-Einstellungen")
        expect(label).to_be_hidden()
        expect(page.locator("#compare-before-size")).to_have_text("3600 × 2400 px")
        expect(page.locator("#compare-after-bytes")).to_be_empty()
        capture(page, screenshot, "vorschau-laedt-de-dunkel")
        page.keyboard.press("Escape")
        expect(page.locator("#image-comparison")).to_be_hidden()
    expect(label).to_be_empty()
    trial.click()
    ready(page)
    expected = invoke(cli, "run", source, root / "Large CLI.webp", "--preset", MAX)
    expect(page.locator("#compare-after-bytes")).to_have_text(f"{expected['output_bytes']:,}".replace(",", ".") + " Byte")
    expect(label).to_contain_text("Zwei Einstellungen geprüft")
    page.locator("#compare-close").click()


def exercise(page, process, window, cli, root, editor_dialog, native_files, screenshot=None):
    root.mkdir()
    reset = page.locator("#reset")
    if reset.is_enabled():
        reset.click()
    appearance = page.locator("#appearance")
    before_appearance = appearance.input_value()
    try:
        appearance.select_option("light")
        with narrow_window(page, window):
            check_editor(page, process, root, editor_dialog, native_files, screenshot)
            appearance.select_option("dark")
            check_outcomes(page, cli, root, screenshot)
        check_delayed(page, cli, root, screenshot)
    finally:
        appearance.select_option(before_appearance)
        page.locator("#language").select_option("de")
        page.reload()
    print("Windows: WebP editor, recipe round trip, preview, export, skip and cancellation checked.", flush=True)
