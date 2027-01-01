"""Exercise an OBS Hybrid MP4 through the CLI and the local MCP server."""

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import time

from mcp_client import McpClient
from webm_timing import check_long_webm, check_packet_loss, check_timeline, decode


FIXTURE = Path(__file__).resolve().parents[1] / "fixtures" / "obs-hybrid-2spuren.mp4"


def cli(binary, *args, success=True):
    result = subprocess.run([binary, *args], capture_output=True, timeout=90)
    if success:
        assert result.returncode == 0, (args, result.stderr, result.stdout)
        return json.loads(result.stdout)
    assert result.returncode != 0, (args, result.stdout)


def unmet(binary, *args):
    result = subprocess.run([binary, *args], capture_output=True, timeout=90)
    report = json.loads(result.stdout)
    assert result.returncode == 1 and report["status"] == "byte_limit_unmet", report
    return report


def check_tone(path, frequency, start=1):
    pcm = subprocess.check_output(["ffmpeg", "-v", "error", "-nostdin", "-i", path, "-map",
                                   "0:a:0", "-ss", str(start), "-t", "1", "-ac", "1", "-ar",
                                   "8000", "-f", "s16le", "-"])
    samples = [v for v, in struct.iter_unpack("<h", pcm)]
    assert len(samples) == 8000
    # At low bitrates AAC can shift phase across packets and introduce extra
    # zero crossings. Identify which of the two source tones survived the export
    # by comparing their energy in 50 ms windows (22 or 44 complete cycles).
    def tone_energy(hz):
        window = 400
        step = math.tau * hz / 8000
        cosines = [math.cos(step * i) for i in range(window)]
        sines = [math.sin(step * i) for i in range(window)]
        power = 0.0
        for offset in range(0, len(samples), window):
            block = samples[offset:offset + window]
            cosine = sum(v * c for v, c in zip(block, cosines))
            sine = sum(v * s for v, s in zip(block, sines))
            power += 2 * (cosine**2 + sine**2) / window
        return power

    wanted = tone_energy(frequency)
    other = tone_energy(440 if frequency == 880 else 880)
    assert wanted > 0.25 * sum(v * v for v in samples) and wanted > 10 * other, (path, frequency, wanted, other)


def check_long_upload(binary, source, output):
    # A longer clip exercises the H.264 rate floor with high-motion material.
    clip = source / "30 Sekunden.mkv"
    encoder = cli(binary, "capabilities")["video"]["profiles"]["mp4_h264_aac"]["encoder"]
    subprocess.run(["ffmpeg", "-v", "error", "-nostdin",
                    "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=30",
                    "-f", "lavfi", "-i", "sine=frequency=440:sample_rate=48000",
                    "-f", "lavfi", "-i", "sine=frequency=880:sample_rate=48000",
                    "-t", "30", "-map", "0:v", "-map", "1:a", "-map", "2:a", "-c:v", encoder,
                    "-b:v", "2500k", "-pix_fmt", "yuv420p", "-g", "60", "-c:a", "aac", "-b:a", "128k",
                    clip], check=True, timeout=180)
    mp4 = source / "30 Sekunden.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-i", clip, "-map", "0",
                    "-c", "copy", mp4], check=True)
    copied = output / "30 Sekunden.mp4"
    cli(binary, "video", "run", mp4, copied, "--audio-stream", "2", "--mode", "copy_only")
    check_copy(mp4, copied, 2)
    check_tone(copied, 880, start=28)
    for ext in ("mp4", "webm"):
        dst = output / ("1 MB." + ext)
        report = cli(binary, "video", "run", clip, dst, "--audio-stream", "2", "--max-bytes", "1000000")
        sizes(report, clip, dst)
        assert dst.stat().st_size <= 1_000_000 and report["audio_stream_index"] == 2
        meta = json.loads(subprocess.check_output(["ffprobe", "-v", "error", "-count_frames",
                                                  "-show_streams", "-show_format", "-of", "json", dst]))
        video, audio = meta["streams"]
        assert (video["width"], video["height"], video["avg_frame_rate"], video["nb_read_frames"]) == (640, 360, "30/1", "900")
        assert (video["codec_name"], audio["codec_name"]) == (("h264", "aac") if ext == "mp4" else ("vp9", "opus"))
        assert abs(float(meta["format"]["duration"]) - 30) < 0.1
        if ext == "webm":
            check_long_webm(clip, dst)
        check_tone(dst, 880, start=28)
        print(f"30 s {ext}: {dst.stat().st_size} / 1000000 bytes, 900 frames, microphone at end")


def check_streams(path, frequency, video_codec, audio_codec):
    metadata = json.loads(subprocess.check_output([
        "ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", path,
    ]))
    streams = metadata["streams"]
    assert [s["codec_name"] for s in streams] == ([video_codec, audio_codec] if frequency else [video_codec])
    video = streams[0]
    assert (video["width"], video["height"], video["pix_fmt"]) == (160, 90, "yuv420p")
    assert video["avg_frame_rate"] == "15/1"
    frames = subprocess.check_output(["ffprobe", "-v", "error", "-count_frames", "-select_streams", "v:0",
                                      "-show_entries", "stream=nb_read_frames", "-of", "csv=p=0", path])
    assert int(frames.strip()) == 45, (path, frames)
    assert abs(float(metadata["format"]["duration"]) - 3.0) < 0.1
    if frequency:
        check_tone(path, frequency)
    return metadata


def check_mp4(path, frequency):
    streams = check_streams(path, frequency, "h264", "aac")["streams"]
    if frequency:
        assert abs(float(streams[1]["duration"]) - 2.88) < 0.12
    with path.open("rb") as stream:
        atoms = []
        while header := stream.read(8):
            length, kind = struct.unpack(">I4s", header)
            assert length >= 8
            atoms.append(kind)
            stream.seek(length - 8, 1)
        assert atoms.index(b"moov") < atoms.index(b"mdat"), atoms


def check_webm(path, frequency):
    metadata = check_streams(path, frequency, "vp9", "opus")
    assert "webm" in metadata["format"]["format_name"].split(",")
    if frequency:
        check_timeline(path, *decode(path))
    with path.open("rb") as stream:
        header = stream.read(48)
    # EBML header and its DocType identify the WebM subset of Matroska.
    assert header.startswith(bytes.fromhex("1a45dfa3"))
    assert bytes.fromhex("428284") + b"webm" in header


def sizes(report, source, output):
    before, after = source.stat().st_size, output.stat().st_size
    assert report["status"] == "written", report
    assert (report["input_bytes"], report["output_bytes"], report["saved_bytes"]) == (
        before, after, before - after)
    assert abs(report["saved_percent"] - (before - after) * 100 / before) < 0.02


def test_cli(binary, source, output):
    capabilities = cli(binary, "capabilities")["video"]
    assert capabilities["profile"] == "mp4_h264_aac" and capabilities["available"]
    assert capabilities["profiles"]["webm_vp9_opus"]["encoder"] == "libvpx-vp9"
    clip = source / "Aufnahme zwei Spuren.mp4"
    shutil.copyfile(FIXTURE, clip)
    original = hashlib.sha256(clip.read_bytes()).digest()
    assert original.hex() == "3f542e849cedef3e9afe09c96489982cd508b1a941b8b1fb5b14b2c91668e903"
    info = cli(binary, "video", "inspect", clip)
    assert [(t["index"], t["title"]) for t in info["audio_tracks"]] == [(1, "Spiel"), (2, "Mikrofon")]
    dest = output / "Web Mikrofon.mp4"
    cli(binary, "video", "plan", clip, dest, success=False)
    cli(binary, "video", "plan", clip, dest, "--audio-stream", "0", success=False)
    cli(binary, "video", "run", clip, clip, "--audio-stream", "2", success=False)
    plan = cli(binary, "video", "plan", clip, dest, "--audio-stream", "2")
    assert plan["kind"] == "video_mp4" and plan["audio_stream_index"] == 2
    saved = output / "plan.json"
    # Reopen a plan from an older probe that only exposed an absent title or a handler name.
    game, mic = plan["source"]["audio_tracks"]
    game["title"] = None
    mic["title"] = "OBS Audio"
    saved.write_text(json.dumps({**plan, "source_sha256": "0" * 64}), encoding="utf-8")
    cli(binary, "run", "--plan", saved, success=False)
    assert not dest.exists()
    changed_tracks = [{**game, "index": 9}, mic]
    changed_source = {**plan["source"], "audio_tracks": changed_tracks}
    saved.write_text(json.dumps({**plan, "source": changed_source}), encoding="utf-8")
    cli(binary, "run", "--plan", saved, success=False)
    assert not dest.exists()
    saved.write_text(json.dumps(plan), encoding="utf-8")
    report = cli(binary, "run", "--plan", saved)
    sizes(report, clip, dest)
    check_mp4(dest, 880)
    first_export = dest.read_bytes()
    assert cli(binary, "video", "run", clip, dest, "--audio-stream", "1")["status"] == "skipped_existing"
    assert dest.read_bytes() == first_export
    assert hashlib.sha256(clip.read_bytes()).digest() == original

    webm = output / "Web Mikrofon.webm"
    cli(binary, "video", "plan", clip, webm, success=False)
    web_plan = cli(binary, "video", "plan", clip, webm, "--audio-stream", "2")
    assert web_plan["kind"] == "video_webm" and web_plan["audio_stream_index"] == 2
    saved.write_text(json.dumps(web_plan), encoding="utf-8")
    report = cli(binary, "run", "--plan", saved)
    assert (report["video_codec"], report["audio_codec"]) == ("vp9", "opus")
    sizes(report, clip, webm)
    check_webm(webm, 880)
    first_webm = webm.read_bytes()
    check_packet_loss(webm)
    assert cli(binary, "video", "run", clip, webm, "--audio-stream", "1")["status"] == "skipped_existing"
    assert first_webm == webm.read_bytes()
    wrong_container = output / "Widerspruch.mp4"
    saved.write_text(json.dumps({**web_plan, "destination": str(wrong_container)}), encoding="utf-8")
    cli(binary, "run", "--plan", saved, success=False)
    assert not wrong_container.exists()
    assert hashlib.sha256(clip.read_bytes()).digest() == original

    stale = source / "Geändert.mp4"
    shutil.copyfile(clip, stale)
    blocked = output / "Geändert.mp4"
    saved.write_text(json.dumps(cli(binary, "video", "plan", stale, blocked, "--audio-stream", "2")))
    with stale.open("ab") as stream:
        stream.write(struct.pack(">I4s", 8, b"free"))
    cli(binary, "run", "--plan", saved, success=False)
    assert not blocked.exists()

    silent = source / "Stumm.mkv"
    subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-i", clip, "-map", "0:v:0", "-c",
                    "copy", silent], check=True)
    silent_out = output / "Stumm.mp4"
    sizes(cli(binary, "video", "run", silent, silent_out), silent, silent_out)
    check_mp4(silent_out, None)
    silent_webm = output / "Stumm.webm"
    sizes(cli(binary, "video", "run", silent, silent_webm), silent, silent_webm)
    check_webm(silent_webm, None)

    large = source / "Große Aufnahme.mp4"
    shutil.copyfile(clip, large)
    with large.open("r+b") as stream:
        stream.seek(0, 2)
        size = 129 * 1024 * 1024
        stream.write(struct.pack(">I4s", size, b"free"))
        stream.seek(size - 9, 1)
        stream.write(b"\0")
    assert cli(binary, "video", "plan", large, output / "Gross.mp4",
               "--audio-stream", "1")["source"]["input_bytes"] == large.stat().st_size
    return clip


def packets(path):
    raw = subprocess.check_output([
        "ffprobe", "-v", "error", "-show_packets", "-show_data_hash", "sha256",
        "-show_entries", "packet=stream_index,pts_time,dts_time,data_hash", "-of", "json", path,
    ], timeout=60)
    tracks = {}
    for packet in json.loads(raw)["packets"]:
        tracks.setdefault(packet["stream_index"], []).append(
            (packet["data_hash"], float(packet["pts_time"]), float(packet["dts_time"])))
    return tracks


def check_copy(source, dest, index):
    before, after = packets(source), packets(dest)
    assert list(sorted(after)) == ([0] if index is None else [0, 1])
    for out, src in enumerate([0] if index is None else [0, index]):
        assert [p[0] for p in before[src]] == [p[0] for p in after[out]]
        assert all(abs(a[k] - b[k]) <= 0.002 for a, b in zip(before[src], after[out])
                   for k in (1, 2)), (src, dest)
    # Decode the entire output, including the first and last frame.
    subprocess.run(["ffmpeg", "-v", "error", "-xerror", "-nostdin", "-i", dest, "-map", "0",
                    "-f", "null", "-"], check=True, timeout=90)


def check_playback_end(binary, clip, output):
    # Reproduce a final OBS picture exactly at the exclusive edit boundary.
    # Hybrid MP4 retains an inactive header. Only edit the final moov's video
    # composition table in a private copy of the fixed 15 fps test fixture.
    data = bytearray(clip.read_bytes())
    table = data.index(b"ctts", data.rindex(b"moov")) - 4
    end = table + struct.unpack_from(">I", data, table)[0]
    # The fifth packet from the end is presented second to last. Later
    # packets still need it as a reference, so removing it is not an option.
    assert data[table + 8] == 1
    assert struct.unpack_from(">Ii", data, end - 40) == (1, 3)
    assert struct.unpack_from(">Ii", data, end - 8) == (1, 0)
    struct.pack_into(">i", data, end - 36, 5)
    struct.pack_into(">i", data, end - 4, -1)
    source = output / "end.mp4"
    source.write_bytes(data)

    def pictures(path):
        raw = subprocess.check_output([
            "ffmpeg", "-v", "error", "-xerror", "-nostdin", "-i", path,
            "-map", "0:v:0", "-fps_mode", "passthrough", "-f", "framehash", "-",
        ], timeout=30)
        return [line.rsplit(b",", 1)[-1] for line in raw.splitlines() if not line.startswith(b"#")]

    original = pictures(clip)
    visible = pictures(source)
    assert len(original) == 45 and visible == original[:-2] + original[-1:]
    for index in (1, 2, None):
        args = ["--audio-stream", str(index)] if index else ["--no-audio"]
        dest = output / f"end-copy-{index}.mp4"
        cli(binary, "video", "run", source, dest, "--mode", "copy_only", *args)
        check_copy(source, dest, index)
        assert pictures(dest) == visible
        assert pictures(output / f"Copy-{index}.mp4") == original


def check_copy_modes(binary, server, clip, output):
    opts = ["--mode", "copy_only"]
    saved = output / "copy-plan.json"
    for index, tone in ((1, 440), (2, 880), (None, None)):
        audio = ["--audio-stream", str(index)] if index else ["--no-audio"]
        dest = output / f"Copy-{index}.mp4"
        plan = cli(binary, "video", "plan", clip, dest, *opts, *audio)
        assert plan["mode"] == "copy_only" and plan["streams"]["video"]["action"] == "copy"
        assert plan["streams"]["audio"]["action"] == ("copy" if index else "omit")
        assert plan["streams"]["audio"]["index"] == index
        saved.write_text(json.dumps(plan), encoding="utf-8")
        report = cli(binary, "run", "--plan", saved)
        assert report["streams"] == plan["streams"] and report["copy_bytes"] == dest.stat().st_size
        sizes(report, clip, dest)
        check_mp4(dest, tone)
        check_copy(clip, dest, index)
        assert cli(binary, "run", "--plan", saved)["status"] == "skipped_existing"
        print(f"Stream copy {index}: {report['copy_bytes']} bytes", flush=True)

    game = output / "Copy-1.mp4"
    size = game.stat().st_size
    exact = output / "Exact.mp4"
    result = cli(binary, "video", "run", clip, exact, "--audio-stream", "1",
                 "--max-bytes", str(size), *opts)
    assert result["output_bytes"] == size
    tiny = output / "Too big.mp4"
    report = unmet(binary, "video", "run", clip, tiny, *opts, "--audio-stream", "1",
                   "--max-bytes", str(size - 1))
    assert report["copy_bytes"] == report["smallest_tested_bytes"] == size
    assert report["output_bytes"] is None and not tiny.exists()
    assert report["streams"]["video"]["action"] == "copy"
    for invalid in ([], ["--audio-stream", "9"], ["--audio-stream", "1", "--no-audio"],
                    ["--no-audio", "--no-audio"], ["--mode", "reencode", "--no-audio"]):
        cli(binary, "video", "plan", clip, tiny, *opts, *invalid, success=False)
    cli(binary, "video", "plan", clip, tiny.with_suffix(".webm"), *opts, "--no-audio", success=False)
    silent = clip.parent / "Stumm.mkv"
    cli(binary, "video", "plan", silent, tiny, *opts, success=False)
    auto = ["--mode", "copy_if_possible"]
    mkv = cli(binary, "video", "plan", silent, tiny, *auto)
    assert mkv["streams"]["video"]["reason"] == "mkv_source"
    assert mkv["streams"]["audio"]["reason"] == "silent_source"
    # Omitting the index still selects a sole AAC track in older plans.
    legacy = cli(binary, "video", "plan", game, output / "legacy.mp4")
    assert legacy["audio_stream_index"] == 1
    for key in ("mode", "no_audio", "streams"):
        del legacy[key]
    saved.write_text(json.dumps(legacy), encoding="utf-8")
    assert cli(binary, "run", "--plan", saved)["streams"]["audio"]["action"] == "reencode"
    muted = output / "Muted.mp4"
    result = cli(binary, "video", "run", game, muted, "--no-audio", *auto)
    assert result["streams"]["audio"]["reason"] == "no_audio"
    check_copy(game, muted, None)
    assert cli(binary, "video", "plan", muted, tiny, *opts)["streams"]["audio"]["reason"] == "silent_source"

    # Dropping a later audio track shortens the container, not the video.
    delayed = clip.parent / "Offset.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-i", clip, "-itsoffset", "0.5",
                    "-i", clip, "-map", "0:v", "-map", "1:a:1", "-c", "copy", delayed], check=True)
    check_selected_duration(binary, server, clip, delayed, output)

    changed = clip.parent / "Changed.mp4"
    shutil.copyfile(clip, changed)
    original = cli(binary, "video", "plan", changed, tiny, *opts, "--audio-stream", "2")
    saved.write_text(json.dumps({**original, "mode": "reencode"}), encoding="utf-8")
    cli(binary, "run", "--plan", saved, success=False)
    saved.write_text(json.dumps(original), encoding="utf-8")
    shutil.copyfile(game, changed)
    cli(binary, "run", "--plan", saved, success=False)
    assert not tiny.exists()

    with McpClient([server, "--source-root", clip.parent, "--output-root", output]) as client:
        for cap in (size, size - 1, 1):
            target = output / f"Auto-{cap}.mp4"
            request = {"source": clip.name, "destination": target.name, "mode": "copy_if_possible",
                       "audio_stream": 1, "max_bytes": cap}
            plan = client.call("plan_video", request)
            assert plan["plan"]["streams"]["video"]["action"] == "copy"
            state, response = completed_job(client, plan)
            report = response["report"]
            assert report["copy_bytes"] == size
            for stream in report["streams"].values():
                assert stream["action"] == ("copy" if cap == size else "reencode")
                assert stream["reason"] == ("compatible" if cap == size else "limit_exceeded")
            if cap == 1:
                assert state["status"] == "byte_limit_unmet" and not target.exists()
            else:
                assert state["status"] == "completed" and target.stat().st_size <= cap
                check_mp4(target, 440)
        batch = client.call("plan_video_batch", {"format": "mp4", "mode": "copy_only",
            "output_root": "stream-copy", "items": [
                {"source": clip.name, "no_audio": True}, {"source": silent.name},
                {"source": changed.name, "audio_stream_index": 1, "max_bytes": 1}]})
        state, response = completed_job(client, batch)
        assert state["status"] == "partial"
        assert [row["status"] for row in response["report"]["items"]] == [
            "written", "failed", "byte_limit_unmet"]
        check_copy(clip, output / "stream-copy" / (clip.stem + "-web.mp4"), None)
    assert not list(output.rglob(".video-*"))


def check_selected_duration(binary, server, clip, delayed, output):
    def verify(path, audio_end):
        data = json.loads(subprocess.check_output([
            "ffprobe", "-v", "error", "-show_frames", "-show_entries",
            "frame=media_type,pts_time,nb_samples:format=duration", "-of", "json", path]))
        pictures = [float(f["pts_time"]) for f in data["frames"] if f["media_type"] == "video"]
        sound = [f for f in data["frames"] if f["media_type"] == "audio"]
        assert len(pictures) == 45 and abs(pictures[-1] - 44 / 15) < 0.002, path
        assert abs(float(data["format"]["duration"]) - max(3, audio_end)) < 0.05, path
        if audio_end:
            check_tone(path, 880)
            end = float(sound[-1]["pts_time"]) + sound[-1]["nb_samples"] / 48_000
            assert abs(end - audio_end) < 0.05, (path, end)
        else:
            assert not sound, path

    with McpClient([server, "--source-root", clip.parent, "--output-root", output]) as client:
        for source, track, end in [(clip, 2, 2.88), (delayed, 1, 3.38)]:
            for muted in (False, True):
                name = f"duration-{track}-{muted}"
                args = ["--no-audio"] if muted else ["--audio-stream", str(track)]
                selection = {"no_audio": True} if muted else {"audio_stream": track}
                expected = 0 if muted else end
                for mode in ("copy_only", "reencode", "copy_if_possible"):
                    dest = output / f"{name}-{mode}.mp4"
                    opts = ["--mode", mode, *args]
                    request = dict(source=source.name, destination="mcp-" + dest.name, mode=mode, **selection)
                    if mode == "copy_if_possible":
                        opts += ["--max-bytes", str(limit)]
                        request["max_bytes"] = limit
                    result = cli(binary, "video", "run", source, dest, *opts)
                    state, response = completed_job(client, client.call("plan_video", request))
                    assert state["status"] == "completed", state
                    for path, report in [(dest, result), (output / request["destination"], response["report"])]:
                        sizes(report, source, path)
                        verify(path, expected)
                        if mode == "copy_only":
                            check_copy(source, path, None if muted else track)
                        if mode == "copy_if_possible":
                            assert path.stat().st_size <= limit < report["copy_bytes"]
                            assert report["streams"]["video"]["reason"] == "limit_exceeded"
                    if mode == "copy_only":
                        limit = dest.stat().st_size - 1
                print(f"{name}: copy, re-encode and fallback passed over CLI and MCP", flush=True)


def check_hash_failures(binary, clip, output):
    """Simulate a missing or changed audio digest without modifying any media."""
    tools = output / "tools"
    tools.mkdir()
    ffmpeg = tools / "ffmpeg"
    ffmpeg.write_text("""#!/usr/bin/env python3
import os
import subprocess
import sys

args = sys.argv[1:]
real = os.environ["REAL_FFMPEG"]
if os.environ["FAULT"] == "short" and "-c:v" in args:
    os.execv(real, [real, *args[:-1], "-t", "2", args[-1]])
if "streamhash" not in args or sys.argv[sys.argv.index("-i") + 1] == os.environ["ORIGINAL"]:
    os.execv(real, [real, *args])
assert args[args.index("-format_version") + 1] == "1"
video, audio = subprocess.check_output([real, *args], text=True).splitlines()
print(video)
if os.environ["FAULT"] == "changed":
    print(audio[:-1] + ("1" if audio[-1] == "0" else "0"))
""", encoding="utf-8")
    ffmpeg.chmod(0o755)
    env = dict(os.environ, PATH=str(tools) + os.pathsep + os.environ["PATH"],
               REAL_FFMPEG=shutil.which("ffmpeg"), ORIGINAL=str(clip))
    short = output / "short.mp4"
    result = subprocess.run(
        [binary, "video", "run", clip.parent / "Offset.mp4", short, "--no-audio"],
        env=dict(env, FAULT="short"), capture_output=True, timeout=30)
    assert result.returncode == 1 and "Die Dauer weicht ab" in json.loads(result.stdout)["message"], result
    assert not short.exists() and not list(output.glob(".video-*"))
    for fault, message in (("missing", "Unvollständige Prüfsummen"),
                           ("changed", "Spurdaten weichen")):
        dest = output / f"{fault}.mp4"
        result = subprocess.run(
            [binary, "video", "run", clip, dest, "--audio-stream", "1", "--mode", "copy_if_possible"],
            env=dict(env, FAULT=fault), capture_output=True, timeout=30)
        assert result.returncode == 1 and message in json.loads(result.stdout)["message"], result
        assert not dest.exists() and not list(output.glob(".video-*"))


def check_upload_limits(binary, clip, output):
    caps = cli(binary, "capabilities")["video"]["profiles"]
    assert all(caps[profile]["max_bytes"] for profile in ("mp4_h264_aac", "webm_vp9_opus"))
    source_hash = hashlib.sha256(clip.read_bytes()).digest()
    for ext, verify in (("mp4", check_mp4), ("webm", check_webm)):
        regular = output / ("Web Mikrofon." + ext)
        dest = output / ("Upload." + ext)
        # Force the encoder to deliver a smaller file than the normal profile.
        limit = regular.stat().st_size * 3 // 4
        plan = cli(binary, "video", "plan", clip, dest, "--max-bytes", str(limit), "--audio-stream", "2")
        assert plan["max_bytes"] == limit and plan["audio_stream_index"] == 2 and not dest.exists()
        saved = output / "Uploadplan.json"
        saved.write_text(json.dumps(plan), encoding="utf-8")
        report = cli(binary, "run", "--plan", saved)
        sizes(report, clip, dest)
        assert report["max_bytes"] == limit and 0 < dest.stat().st_size <= limit
        verify(dest, 880)
        valid = dest.read_bytes()
        assert cli(binary, "run", "--plan", saved)["status"] == "skipped_existing"
        assert dest.read_bytes() == valid

        tiny = output / ("Zu klein." + ext)
        failed = unmet(binary, "video", "run", clip, tiny, "--audio-stream", "2", "--max-bytes", "1")
        assert failed["max_bytes"] == 1 and failed["smallest_tested_bytes"] > 1
        assert failed["output_bytes"] is None and not tiny.exists()
        assert not list(output.glob(".video-*"))
        print(f"{ext}: normal {regular.stat().st_size}, limit {limit}, written {len(valid)} bytes")

        # An upper bound also applies to sources without audio.
        silent = clip.parent / "Stumm.mkv"
        silent_target = output / ("Stumm begrenzt." + ext)
        muted_limit = (output / ("Stumm." + ext)).stat().st_size * 4 // 5
        muted = cli(binary, "video", "run", silent, silent_target, "--max-bytes", str(muted_limit))
        assert muted["audio_stream_index"] is None and silent_target.stat().st_size <= muted_limit
        verify(silent_target, None)

    roomy = output / "Viel Platz.mp4"
    report = cli(binary, "video", "run", clip, roomy, "--max-bytes", str(2**64 - 1), "--audio-stream", "1")
    sizes(report, clip, roomy)
    assert report["max_bytes"] == 2**64 - 1
    check_mp4(roomy, 440)

    invalid_target = output / "Ungueltig.mp4"
    for opts in (["0"], ["-1"], ["1.5"], ["18446744073709551616"], ["30000", "--max-bytes", "40000"], []):
        cli(binary, "video", "plan", clip, invalid_target, "--audio-stream", "2", "--max-bytes", *opts, success=False)
    plan = cli(binary, "video", "plan", clip, invalid_target, "--audio-stream", "2")
    saved.write_text(json.dumps({**plan, "max_bytes": 0}), encoding="utf-8")
    cli(binary, "run", "--plan", saved, success=False)
    assert not invalid_target.exists()
    assert hashlib.sha256(clip.read_bytes()).digest() == source_hash


def completed_job(client, plan):
    job = client.call("run_job", {"plan_id": plan["plan_id"]})
    key = {"job_id": job["job_id"]}
    deadline = time.monotonic() + 60
    while time.monotonic() < deadline:
        state = client.call("get_job_status", key)
        if state["status"] not in ("running", "cancelling"):
            return state, client.call("get_report", key)
        time.sleep(0.1)
    raise AssertionError(f"Unfinished video job: {key}")


def test_mcp(server, clip, output):
    with McpClient([server, "--source-root", clip.parent, "--output-root", output]) as client:
        try:
            client.call("plan_video", {"source": clip.name, "destination": "../ausserhalb.mp4", "audio_stream": 1})
        except RuntimeError:
            pass
        else:
            raise AssertionError("MCP accepted a destination outside its root")
        tracks = client.call("inspect_video", {"source": clip.name})["audio_tracks"]
        assert [t["title"] for t in tracks] == ["Spiel", "Mikrofon"]
        for ext, check in (("mp4", check_mp4), ("webm", check_webm)):
            dst = output / ("Spiel." + ext)
            plan = client.call("plan_video", {"source": clip.name, "destination": dst.name, "audio_stream": 1})
            state, result = completed_job(client, plan)
            assert state["status"] == "completed", state
            assert result["report"]["kind"] == result["summary"]["kind"] == "video_" + ext
            persisted = json.loads((output / result["report_file"]["path"]).read_bytes())
            assert persisted == result["report"]
            sizes(result["report"], clip, dst)
            check(dst, 440)
            for limit in (dst.stat().st_size * 3 // 4, 1):
                limited = output / f"Spiel-{limit}.{ext}"
                plan = client.call("plan_video", {"source": clip.name, "destination": limited.name,
                                                  "max_bytes": limit, "audio_stream": 1})
                assert plan["plan"]["max_bytes"] == limit
                state, outcome = completed_job(client, plan)
                report, summary = outcome["report"], outcome["summary"]
                assert state["max_bytes"] == summary["max_bytes"] == report["max_bytes"] == limit
                assert json.loads((output / outcome["report_file"]["path"]).read_bytes()) == report
                if limit == 1:
                    assert state["status"] == summary["status"] == report["status"] == "byte_limit_unmet"
                    assert summary["written"] == 0 and summary["skipped"] == 1
                    assert state["smallest_tested_bytes"] == summary["smallest_tested_bytes"] == report["smallest_tested_bytes"] > limit
                    assert not limited.exists()
                else:
                    assert state["status"] == "completed" and summary["written"] == 1
                    sizes(report, clip, limited)
                    assert limited.stat().st_size <= limit
                    check(limited, 440)


def recheck_video_destination(server, clip, output):
    # This file only becomes a hard link after planning. The approved plan
    # needs a fresh root and path check even when its original target was free.
    outside = output.parent / "Original außerhalb der Freigabe.mp4"
    original = b"existing file"
    outside.write_bytes(original)
    target = output / "Geplante Ausgabe.mp4"
    with McpClient([server, "--source-root", clip.parent, "--output-root", output]) as client:
        plan = client.call("plan_video", {"source": clip.name, "destination": target.name, "audio_stream": 1})
        target.hardlink_to(outside)
        try:
            client.call("run_job", {"plan_id": plan["plan_id"]})
        except RuntimeError as error:
            assert "hartverlinkt" in str(error), error
        else:
            raise AssertionError("MCP accepted a hard-linked destination introduced after planning")
        assert target.samefile(outside) and outside.read_bytes() == original


def cancel_video(server, clip, output):
    source = clip.parent / "Lange Aufnahme.mkv"
    subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-stream_loop", "99", "-i", clip,
                    "-map", "0", "-c", "copy", source], check=True)
    for suffix in (".mp4", ".webm"):
        cancel_running_export(server, source, output / ("Abgebrochen" + suffix))
        cancel_running_export(server, source, output / ("Upload abgebrochen" + suffix), max_bytes=1_000_000)

    long_mp4 = clip.parent / "Long copy.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-nostdin", "-stream_loop", "99", "-i", clip,
                    "-map", "0", "-c", "copy", long_mp4], check=True)
    cancel_running_export(server, long_mp4, output / "Cancelled copy.mp4", mode="copy_only")


def cancel_running_export(server, source, dest, *, max_bytes=None, mode="reencode"):
    output = dest.parent
    with McpClient([server, "--source-root", source.parent, "--output-root", output]) as client:
        params = {"source": source.name, "destination": dest.name, "audio_stream": 2, "mode": mode}
        if max_bytes is not None:
            params["max_bytes"] = max_bytes
        plan = client.call("plan_video", params)
        job = client.call("run_job", {"plan_id": plan["plan_id"]})
        key = {"job_id": job["job_id"]}
        deadline = time.monotonic() + 30
        while not any(output.glob(".video-*" + dest.suffix)):
            assert time.monotonic() < deadline, "Encoder did not start"
            time.sleep(0.01)
        client.call("cancel_job", key)
        while client.call("get_job_status", key)["status"] in ("running", "cancelling"):
            assert time.monotonic() < deadline, "Encoder did not stop"
            time.sleep(0.05)
        assert client.call("get_report", key)["report"]["status"] == "cancelled"
        assert not dest.exists() and not any(output.glob(".video-*" + dest.suffix))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("binary", type=Path)
    parser.add_argument("server", type=Path)
    parser.add_argument("--long-upload", action="store_true", help="Also encode a 30-second clip to fit 1 MB.")
    args = parser.parse_args()
    binary, server = args.binary.resolve(strict=True), args.server.resolve(strict=True)
    with tempfile.TemporaryDirectory(prefix="obs-mp4-") as directory:
        source, output = (Path(directory) / part for part in ("Quellen", "Ausgaben"))
        source.mkdir()
        output.mkdir()
        clip = test_cli(binary, source, output)
        check_copy_modes(binary, server, clip, output)
        check_playback_end(binary, clip, output)
        if sys.platform == "linux":
            check_hash_failures(binary, clip, output)
        check_upload_limits(binary, clip, output)
        test_mcp(server, clip, output)
        recheck_video_destination(server, clip, output)
        cancel_video(server, clip, output)
        if args.long_upload:
            check_long_upload(binary, source, output)
    print("MP4 and WebM passed: OBS Hybrid MP4, silent MKV, selected tones, upload limits, saved plans and cancellation.")
