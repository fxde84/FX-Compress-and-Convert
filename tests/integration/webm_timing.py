"""Verify decoded VP9/Opus timelines, including a deliberately lost packet."""
import hashlib
import json
from pathlib import Path
import subprocess
import tempfile


RATE = 48_000
OBS_SAMPLES = 138_240  # Both AAC tracks stop at 2.88 s, before the last picture.
TOLERANCE = 0.00101  # WebM rounds timestamps to milliseconds.


def probe(path, *args):
    # Keep diagnostics on stderr. A successful exit alone cannot rule out packet loss.
    return json.loads(subprocess.check_output(
        ["ffprobe", "-v", "repeat", *args, "-of", "json", path], timeout=60))


def decode(path, audio_index=1, channels=2):
    data = probe(path, "-show_frames", "-show_entries",
                 "stream=sample_rate,channels:frame=stream_index,pts_time,duration_time,nb_samples")
    track = data["streams"][audio_index]
    assert (int(track["sample_rate"]), track["channels"]) == (RATE, channels), (path, track)
    video = [f for f in data["frames"] if f["stream_index"] == 0]
    audio = [f for f in data["frames"] if f["stream_index"] == audio_index]
    assert video and audio and all(f["nb_samples"] > 0 for f in audio), path
    return video, audio


def pts(frame):
    return float(frame["pts_time"])


class AudioGap(AssertionError):
    """A forward jump in decoded audio timestamps."""


def check_timeline(path, video, audio, *, frames=45, fps=15, samples=OBS_SAMPLES,
                   video_start=0, audio_start=0):
    assert len(video) == frames, (path, len(video), frames)
    for i, frame in enumerate(video):
        delta = pts(frame) - (video_start + i / fps)
        assert abs(delta) <= TOLERANCE, (path, i, delta)
    end = pts(video[-1]) + float(video[-1]["duration_time"])
    assert abs(end - (video_start + frames / fps)) <= TOLERANCE, (path, end)

    count = 0
    for frame in audio:
        delta = pts(frame) - (audio_start + count / RATE)
        if count and delta > TOLERANCE:
            raise AudioGap(f"{path.name}: gap of {delta * 1000:.2f} ms at sample {count}")
        assert abs(delta) <= TOLERANCE, (path, count, delta)
        count += frame["nb_samples"]
    assert count == samples, (path, count, samples)
    end = pts(audio[-1]) + audio[-1]["nb_samples"] / RATE
    assert abs(end - (audio_start + samples / RATE)) <= TOLERANCE, (path, end)
    print(f"{path.name}: {frames} frames, {count} samples/channel, continuous timestamps")


def check_long_webm(source, dest):
    # AAC priming depends on the encoder. Measure the selected microphone track.
    pictures, microphone = decode(source, audio_index=2, channels=1)
    video, audio = decode(dest, channels=1)
    lead = pts(pictures[0]) - pts(microphone[0])
    exported = pts(video[0]) - pts(audio[0])
    print(f"Audio lead (ms): source {lead * 1000:.2f}, WebM {exported * 1000:.2f}")
    # The first picture may move to the nearest 30 fps boundary.
    assert abs(min(pts(video[0]), pts(audio[0]))) <= TOLERANCE
    assert abs(exported - lead) <= 0.5 / 30 + TOLERANCE, (lead, exported)
    check_timeline(dest, video, audio, frames=900, fps=30,
                   samples=sum(f["nb_samples"] for f in microphone),
                   video_start=pts(video[0]), audio_start=pts(audio[0]))


def check_packet_loss(source):
    packets = probe(source, "-select_streams", "a:0", "-show_packets",
                    "-show_data_hash", "sha256")["packets"]
    packet = packets[len(packets) // 2]
    data = bytearray(source.read_bytes())
    # SimpleBlock with a one-byte track number, two-byte timestamp and flags.
    pos, size = int(packet["pos"]), int(packet["size"])
    start = pos + 4
    payload = data[start:start + size]
    if (pos < 0 or size < 2 or len(payload) != size or not data[pos] & 0x80
            or data[pos + 3] & 0x06  # lacing
            or "SHA256:" + hashlib.sha256(payload).hexdigest() != packet["data_hash"]):
        raise RuntimeError("Cannot locate an unambiguous Opus payload")
    # Opus code 3 with an invalid frame count of zero. Preserve the block size.
    data[start:start + 2] = bytes([payload[0] | 3, 0])
    with tempfile.TemporaryDirectory() as tmp:
        broken = Path(tmp) / "damaged.webm"
        broken.write_bytes(data)
        video, audio = decode(broken)
        missing = OBS_SAMPLES - sum(f["nb_samples"] for f in audio)
        assert missing == 960, f"Expected one lost 20 ms packet, missing {missing} samples"
        try:
            check_timeline(broken, video, audio)
        except AudioGap as error:
            print(f"Detected packet loss ({missing} samples/channel): {error}")
        else:
            raise AssertionError("Missed the damaged Opus packet")
