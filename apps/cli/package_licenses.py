"""Resolve the locked CLI and MCP dependencies for the current Cargo target."""
from pathlib import Path
import subprocess


ROOT = Path(__file__).resolve().parents[2]
NOTICES = ROOT / "licenses"
PREFIXES = ("license", "licence", "unlicense", "copying", "copyright", "notice", "patents")


def dependencies(edges):
    # Keep both versions when the two tools pull in different releases of a crate.
    tree = subprocess.check_output([
        "cargo", "tree", "--locked", "--offline", "--prefix", "none", "--edges", edges,
        "-p", "compression-tool", "-p", "compression-mcp", "--format", "{p}",
    ], cwd=ROOT, encoding="utf-8")
    keys = set()
    for line in tree.splitlines():
        if line.strip():
            name, version, *_ = line.split()
            keys.add((name, version.removeprefix("v")))
    return keys


def crate_files(packages, edges="normal"):
    """Yield the original files and their versioned destinations under licenses/."""
    roots = {(p["name"], p["version"]): Path(p["manifest_path"]).parent for p in packages}
    # These crates omit a standalone license for the bindings or Rust code.
    # Match the reviewed versions so an update with missing notices needs a fresh check.
    shared = {
        ("alloc-stdlib", "0.2.4"): roots["alloc-no-stdlib", "2.0.4"] / "LICENSE",
        ("turbojpeg-sys", "1.2.0"): roots["turbojpeg", "1.5.1"] / "LICENSE",
        # Upstream LICENSE is a symlink to vendor/LICENSE.
        ("lcms2-sys", "4.2.0"): roots["lcms2-sys", "4.2.0"] / "vendor/LICENSE",
        # njaard/libavif-rs, LICENSE blob cd3373bf285fc497f318049924ba2295e3a0e2c0
        ("libavif-sys", "0.18.0+libavif.1.4.2"): NOTICES / "libavif-rs/LICENSE",
        ("libaom-sys", "0.18.1+libaom.3.15.3"): NOTICES / "libavif-rs/LICENSE",
        ("libwebp-sys", "0.9.6"): NOTICES / "libwebp-sys/LICENSE-MIT",
        **{(name, "0.9.0"): NOTICES / "heifer/LICENSE-MIT"
           for name in ("heifer", "heifer-hevc-enc", "heifer-hevc-dec", "heifer-isobmff")},
        **{key: NOTICES / "gamut/LICENSE-MIT" for key in (
            ("gamut-core", "3.0.0"), ("gamut-jxl", "0.5.0"), ("gamut-jxl-sys", "0.1.1"),
            ("gamut-codec-abi", "0.1.2"))},
    }
    for name, version in sorted(dependencies(edges)):
        if name in {"compression-tool", "compression-mcp", "compression-core"}:
            continue  # Covered by the package's top-level LICENSE.
        key = (name, version)
        files = [f for f in roots[key].iterdir() if f.is_file() and f.name.lower().startswith(PREFIXES)]
        if key in shared:
            files.append(shared[key])
            if name in {"libaom-sys", "libwebp-sys"}:
                files.extend([roots[key] / "Cargo.toml.orig", NOTICES / name / "NOTICE.txt"])
        if not any(f.name.lower().startswith(("license", "licence", "copying", "unlicense")) for f in files):
            raise ValueError(f"No license file for {name} {version}")
        for source in files:
            yield source, Path(f"{name}-{version}") / source.name
