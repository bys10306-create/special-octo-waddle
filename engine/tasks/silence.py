"""Silence detection and the math that turns silences into keep-ranges."""
from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass

from engine.core.ffmpeg import ffmpeg_bin, probe

_SILENCE_START = re.compile(r"silence_start:\s*(-?\d+(?:\.\d+)?)")
_SILENCE_END = re.compile(r"silence_end:\s*(-?\d+(?:\.\d+)?)")


@dataclass(frozen=True)
class Interval:
    start: float
    end: float

    def duration(self) -> float:
        return max(0.0, self.end - self.start)


def parse_silencedetect(stderr: str) -> list[Interval]:
    """Parse FFmpeg ``silencedetect`` output into intervals."""
    starts = [float(m) for m in _SILENCE_START.findall(stderr)]
    ends = [float(m) for m in _SILENCE_END.findall(stderr)]
    return [Interval(max(0.0, s), max(0.0, e)) for s, e in zip(starts, ends)]


def keep_intervals(
    duration: float,
    silences: list[Interval],
    *,
    padding: float = 0.15,
    min_keep: float = 0.2,
) -> list[Interval]:
    """Invert silences into ranges to keep, leaving ``padding`` around speech."""
    if duration <= 0:
        return []

    merged: list[Interval] = []
    for silence in sorted(silences, key=lambda i: i.start):
        start = max(0.0, silence.start - padding)
        end = min(duration, silence.end + padding)
        if merged and start <= merged[-1].end:
            merged[-1] = Interval(merged[-1].start, max(merged[-1].end, end))
        else:
            merged.append(Interval(start, end))

    keeps: list[Interval] = []
    cursor = 0.0
    for silence in merged:
        if silence.start > cursor:
            keeps.append(Interval(cursor, min(silence.start, duration)))
        cursor = max(cursor, silence.end)
    if cursor < duration:
        keeps.append(Interval(cursor, duration))

    return [k for k in keeps if k.duration() >= min_keep]


def detect_silence(
    path: str,
    *,
    noise_db: float = -35.0,
    min_silence: float = 0.5,
) -> list[Interval]:
    """Run FFmpeg silencedetect over ``path`` and return silent intervals."""
    info = probe(path)
    if not info.has_audio:
        return []
    cmd = [
        ffmpeg_bin(), "-hide_banner", "-i", str(path),
        "-af", f"silencedetect=noise={noise_db}dB:d={min_silence}",
        "-f", "null", "-",
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    return parse_silencedetect(proc.stderr)
