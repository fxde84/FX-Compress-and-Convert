"""Verify the extracted CLI/MCP artifact against its build and locked dependencies."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile


ROOT = Path(__file__).resolve().parents[2]


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def compare(original, packaged):
    if not original.stat().st_size or digest(original) != digest(packaged):
        raise ValueError(f"Package file differs from {original}: {packaged}")


def check(package):
    sys.path.insert(0, str(ROOT / "apps/cli"))
    from package_licenses import crate_files

    suffix = ".exe" if os.name == "nt" else ""
    for binary in ("compression-tool", "compression-mcp"):
        compare(ROOT / "target/release" / (binary + suffix), package / (binary + suffix))
    for relative in (
        "LICENSE", "tools/install_mcp.py", "docs/mcp.md", "docs/en/mcp.md",
        "docs/mcp-bericht-comic-look.md", "docs/rgba-stapel.md",
    ):
        compare(ROOT / relative, package / relative)
    for recipe in (ROOT / "examples").glob("icon-katalog*.json"):
        compare(recipe, package / "examples" / recipe.name)

    metadata = json.loads(subprocess.check_output(
        ["cargo", "metadata", "--locked", "--offline", "--format-version=1"], cwd=ROOT))
    # Validate the target's runtime tree against the locked sources, even when
    # a notice was already missing from the staging directory.
    runtime = set()
    for source, relative in crate_files(metadata["packages"], edges="normal,no-proc-macro"):
        compare(source, package / "licenses" / relative)
        runtime.add(relative.parent)
    # Check representative direct and transitive dependencies independently of
    # the collector. Keep distinct versions such as sha2 0.10 and 0.11.
    sample = {"kamadak-exif", "mutate_once", "mp4ameta", "oxipng", "png", "anyhow",
              "serde", "sha2", "flate2", "tempfile"}
    found = set()
    for crate in metadata["packages"]:
        name = crate["name"]
        directory = Path(f"{name}-{crate['version']}")
        if name in sample and directory in runtime:
            dest = package / "licenses" / directory
            found.add(name)
            filenames = ("LICENSE",) if name in {"kamadak-exif", "mutate_once", "oxipng"} else (
                "LICENSE-APACHE", "LICENSE-MIT")
            for filename in filenames:
                compare(Path(crate["manifest_path"]).parent / filename, dest / filename)
    if sample != found:
        raise ValueError(f"Missing runtime license samples: {sorted(sample - found)}")
    # Also cover native codec notices and macro dependencies in the archive.
    staged = ROOT / "target/release/licenses"
    for source in staged.rglob("*"):
        if source.is_file():
            compare(source, package / "licenses" / source.relative_to(staged))
    print(f"Verified license files for {len(runtime)} runtime dependencies.")

    server = package / ("compression-mcp" + suffix)
    with tempfile.TemporaryDirectory() as temp:
        subprocess.run(
            [sys.executable, "tools/install_mcp.py", "--directory", temp,
             "--binary", server.name, "--sha256", digest(server)],
            cwd=package, check=True,
        )
        compare(server, Path(temp) / server.name)
    print("CLI/MCP package files and standalone installation verified.")


if __name__ == "__main__":
    check(Path(sys.argv[1]).resolve())
