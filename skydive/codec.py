"""Media codec helpers.

The original app speaks WebRTC with Opus audio at 48 kHz stereo and H.264/H.265
Annex B video. This module implements the wire-level helpers that are needed
independently of any platform: 48 kHz stereo PCM <-> Opus (via ffmpeg when
available), Annex B start-code scanning / NAL unit parsing, and a small
frame-token estimator used for telemetry.
"""

from __future__ import annotations

import shutil
import subprocess
from dataclasses import dataclass
from typing import Optional

SAMPLE_RATE = 48000
CHANNELS = 2
BYTES_PER_SAMPLE = 2  # 16-bit signed PCM

# Opus TOC configs 16..31 are 48 kHz CELT or hybrid; tests accept any packet.
OPUS_SILENCE_PACKET = bytes([0xF8, 0xFF, 0xFE])


class MediaError(Exception):
    pass


def pcm_bytes_to_monotonic_ms(num_bytes: int) -> float:
    """Duration in ms of `num_bytes` of 48 kHz stereo 16-bit PCM."""
    return num_bytes / (SAMPLE_RATE * CHANNELS * BYTES_PER_SAMPLE) * 1000.0


def require_stereo_48k(sample_rate: int, channels: int) -> None:
    """Mirror the app's check: 'Skydive audio requires 48 kHz stereo PCM.'"""
    if sample_rate != SAMPLE_RATE or channels != CHANNELS:
        raise MediaError("Skydive audio requires 48 kHz stereo PCM.")


def opus_available() -> bool:
    return shutil.which("ffmpeg") is not None


def encode_opus(pcm: bytes, bitrate: int = 64000, frame_ms: int = 20) -> bytes:
    """Encode interleaved 16-bit stereo 48 kHz PCM to Opus in an Ogg container."""
    if not opus_available():
        raise MediaError("ffmpeg is required for Opus encoding")
    proc = subprocess.run(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-f",
            "s16le",
            "-ar",
            str(SAMPLE_RATE),
            "-ac",
            str(CHANNELS),
            "-i",
            "pipe:0",
            "-c:a",
            "libopus",
            "-b:a",
            str(bitrate),
            "-frame_duration",
            str(frame_ms),
            "-f",
            "ogg",
            "pipe:1",
        ],
        input=pcm,
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0:
        raise MediaError(
            proc.stderr.decode("utf-8", "replace").strip() or "opus encode failed"
        )
    return proc.stdout


def decode_opus(ogg: bytes) -> bytes:
    """Decode an Ogg Opus stream to interleaved 16-bit stereo 48 kHz PCM."""
    if not opus_available():
        raise MediaError("ffmpeg is required for Opus decoding")
    proc = subprocess.run(
        [
            "ffmpeg",
            "-loglevel",
            "error",
            "-i",
            "pipe:0",
            "-f",
            "s16le",
            "-ar",
            str(SAMPLE_RATE),
            "-ac",
            str(CHANNELS),
            "pipe:1",
        ],
        input=ogg,
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0:
        raise MediaError(
            proc.stderr.decode("utf-8", "replace").strip() or "opus decode failed"
        )
    return proc.stdout


# H.264 / H.265 Annex B

ANNEX_B_START_CODES = (b"\x00\x00\x00\x01", b"\x00\x00\x01")


@dataclass
class NalUnit:
    codec: str  # "avc" or "hevc"
    nal_type: int
    offset: int
    data: bytes
    keyframe: bool = False

    @property
    def kind(self) -> str:
        if self.codec == "avc":
            return {1: "slice", 5: "idr", 7: "sps", 8: "pps", 6: "sei"}.get(
                self.nal_type, f"avc-{self.nal_type}"
            )
        return {
            0: "slice",
            1: "slice_dependent",
            19: "idr",
            20: "idr",
            32: "vps",
            33: "sps",
            34: "pps",
            39: "sei",
        }.get(self.nal_type, f"hevc-{self.nal_type}")


def split_annex_b(data: bytes) -> list[bytes]:
    """Split an Annex B byte stream into NAL units (without start codes)."""
    positions: list[tuple[int, int]] = []
    i = 0
    n = len(data)
    while i < n - 2:
        if data[i] == 0 and data[i + 1] == 0:
            if data[i + 2] == 1:
                positions.append((i, i + 3))
                i += 3
                continue
            if i + 3 < n and data[i + 2] == 0 and data[i + 3] == 1:
                positions.append((i, i + 4))
                i += 4
                continue
        i += 1
    out = []
    for idx, (_, start) in enumerate(positions):
        end = positions[idx + 1][0] if idx + 1 < len(positions) else n
        out.append(data[start:end])
    return out


def parse_annex_b(data: bytes, codec: str = "avc") -> list[NalUnit]:
    """Parse NAL units with type/keyframe information."""
    units = []
    # find offsets too (split_annex_b loses them)
    positions: list[tuple[int, int]] = []
    i, n = 0, len(data)
    while i < n - 2:
        if data[i] == 0 and data[i + 1] == 0:
            if data[i + 2] == 1:
                positions.append((i, i + 3))
                i += 3
                continue
            if i + 3 < n and data[i + 2] == 0 and data[i + 3] == 1:
                positions.append((i, i + 4))
                i += 4
                continue
        i += 1
    for idx, (off, start) in enumerate(positions):
        end = positions[idx + 1][0] if idx + 1 < len(positions) else n
        nal = data[start:end]
        if not nal:
            continue
        if codec == "avc":
            ntype = nal[0] & 0x1F
            key = ntype == 5
        else:
            ntype = (nal[0] >> 1) & 0x3F
            key = ntype in (19, 20)
        units.append(
            NalUnit(codec=codec, nal_type=ntype, offset=off, data=nal, keyframe=key)
        )
    return units


def annex_b_start_code_lengths(data: bytes) -> list[int]:
    """Return lengths (3 or 4) of the start codes in an Annex B stream.

    Matches the telemetry field `annex_b_start_code_lengths`.
    """
    lengths = []
    i, n = 0, len(data)
    while i < n - 3:
        if data[i] == 0 and data[i + 1] == 0:
            if data[i + 2] == 1:
                lengths.append(3)
                i += 3
                continue
            if data[i + 2] == 0 and data[i + 3] == 1:
                lengths.append(4)
                i += 4
                continue
        i += 1
    return lengths


def is_keyframe(units: list[NalUnit]) -> bool:
    return any(u.keyframe for u in units)


def first_frame_type(data: bytes, codec: str = "avc") -> Optional[int]:
    units = parse_annex_b(data, codec)
    if not units:
        return None
    return (
        5
        if codec == "avc" and units[0].nal_type == 5
        else (units[0].nal_type if codec == "hevc" else units[0].nal_type)
    )


# Frame-token estimate


def frame_tokens(width: int, height: int) -> int:
    """A rough token cost for one frame (patch-grid estimate).

    The original divides frames into patches for the vision encoder; this is
    an approximation used only for local telemetry / budgeting.
    """
    patch = 14
    cols = max(1, (width + patch - 1) // patch)
    rows = max(1, (height + patch - 1) // patch)
    return cols * rows


def estimate_bits_per_second(points: int, hz: float) -> float:
    return points * hz
