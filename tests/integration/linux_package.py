"""Run the same Linux x64 CLI/MCP archive on each supported Ubuntu runner."""
import argparse
import os
from pathlib import Path
import platform
import subprocess
import sys
import tempfile
import zipfile

from cli_package import digest
from mcp_client import McpClient


def verify(path, expected):
    actual = digest(path)
    print(f"SHA-256 {path.name}: {actual}")
    if actual != expected:
        raise ValueError(f"SHA-256 mismatch for {path.name}, expected {expected}")


def run(*args):
    result = subprocess.run(args)
    print(f"{' '.join(map(str, args))} exit={result.returncode}")
    result.check_returncode()


def check(archive, system, version, hashes):
    release = platform.freedesktop_os_release()
    print(release["PRETTY_NAME"], platform.machine(), os.confstr("CS_GNU_LIBC_VERSION"))
    if system != f'{release["ID"]}-{release["VERSION_ID"]}' or platform.machine() != "x86_64":
        raise RuntimeError(f"Expected {system} x64")
    verify(archive, hashes[0])
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        with zipfile.ZipFile(archive) as package:
            package.extractall(root)
        cli, mcp = root / "compression-tool", root / "compression-mcp"
        verify(cli, hashes[1])
        verify(mcp, hashes[2])
        for binary in (cli, mcp):
            with binary.open("rb") as stream:
                header = stream.read(20)
            # ELF64, little-endian, EM_X86_64.
            if header[:6] != b"\x7fELF\x02\x01" or header[18:20] != b"\x3e\x00":
                raise ValueError(f"Expected an x86-64 ELF binary: {binary}")
            binary.chmod(0o755)
            run("ldd", binary)

        identity = subprocess.check_output([cli, "--version"], text=True).strip()
        print(f"{identity} exit=0")
        if identity != f"compression-tool {version}":
            raise ValueError("Unexpected CLI version")
        source, output = root / "input", root / "output"
        source.mkdir()
        output.mkdir()
        with McpClient([mcp, "--source-root", source, "--output-root", output]) as client:
            server = client.initialized["serverInfo"]
            if (server["name"], server["version"]) != ("compression-mcp", version):
                raise ValueError(f"Unexpected MCP identity: {server}")
        print(f"{server['name']} {server['version']} exit=0")

        run("ffmpeg", "-version")
        run("ffprobe", "-version")
        for test, options in (("audio_cli", []), ("video_cli", ["--long-upload"]), ("video_batch", [])):
            run(sys.executable, "-u", Path(__file__).with_name(test + ".py"), cli, mcp, *options)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--system", required=True, choices=["ubuntu-24.04", "ubuntu-26.04"])
    parser.add_argument("--version", required=True)
    parser.add_argument("--sha256", nargs=3, required=True, metavar=("ZIP", "CLI", "MCP"))
    args = parser.parse_args()
    check(args.archive, args.system, args.version, args.sha256)
