"""Collect the CLI documentation and bundled codec notices for local and CI packages."""
import argparse
import json
import shutil
import subprocess
from pathlib import Path

from package_licenses import crate_files

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--release-dir", type=Path, default=Path("target/release"))
release = parser.parse_args().release_dir
notices = release / "licenses"

for relative in (
    Path("LICENSE"), Path("tools/install_mcp.py"),
    Path("docs/mcp.md"), Path("docs/en/mcp.md"),
    Path("docs/mcp-bericht-comic-look.md"), Path("docs/rgba-stapel.md"),
    *sorted(Path("examples").glob("icon-katalog*.json")),
):
    dest = release / relative
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(relative, dest)
packages = json.loads(subprocess.check_output(["cargo", "metadata", "--format-version=1", "--locked"]))["packages"]
roots = {p["name"]: Path(p["manifest_path"]).parent for p in packages}
for source, relative in crate_files(packages):
    dest = notices / relative
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, dest)

# Keep the separate native codec notices, including bundled third-party sources.
shutil.copytree("licenses/heifer", notices / "heifer", dirs_exist_ok=True)
shutil.copytree("licenses/gamut", notices / "gamut", dirs_exist_ok=True)
native = roots["jpegxl-src"] / "libjxl"
for sub in ("", "third_party/brotli", "third_party/highway", "third_party/skcms"):
    dest = notices / "libjxl" / sub
    dest.mkdir(parents=True, exist_ok=True)
    for name in ("LICENSE", "LICENSE-BSD3", "PATENTS", "AUTHORS"):
        if (native / sub / name).is_file():
            shutil.copyfile(native / sub / name, dest / name)
for package, native in (("libavif-sys", "libavif"), ("libaom-sys", "vendor")):
    dest = notices / package
    dest.mkdir(parents=True, exist_ok=True)
    for name in ("LICENSE", "PATENTS"):
        source = roots[package] / native / name
        if source.is_file():
            shutil.copyfile(source, dest / name)
dest = notices / "lcms2"
dest.mkdir(parents=True, exist_ok=True)
shutil.copyfile(roots["lcms2"] / "LICENSE", dest / "rust-lcms2-LICENSE")
shutil.copyfile(roots["lcms2-sys"] / "vendor/LICENSE", dest / "LittleCMS-LICENSE")
native = roots["turbojpeg-sys"] / "libjpeg-turbo"
dest = notices / "jpeg"
dest.mkdir(parents=True, exist_ok=True)
for name in ("LICENSE.md", "README.ijg"):
    shutil.copyfile(native / name, dest / name)
shutil.copyfile(roots["turbojpeg"] / "LICENSE", dest / "rust-turbojpeg-LICENSE")
(dest / "NOTICE.txt").write_text("This software is based in part on the work of the Independent JPEG Group.\n", encoding="utf-8")
dest = notices / "webp"
dest.mkdir(parents=True, exist_ok=True)
native = roots["libwebp-sys"] / "vendor"
for name in ("COPYING", "PATENTS"):
    shutil.copyfile(native / name, dest / name)
