"""Thin, dependency-free helpers around FFmpeg / FFprobe.

Nothing heavy is imported at module level, so this module can be imported in
CI without FFmpeg installed.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence


class FFmpegError(RuntimeError):
    """Raised when the FFmpeg / FFprobe binary is missing or fails."""


def _bundled(name: str) -> str | None:
    """Find a binary shipped with the app (PyInstaller bundle or next to the exe)."""
    roots = []
    bundle = getattr(sys, "_MEIPASS", None)
    if bundle:
        roots.append(Path(bundle))
    roots.append(Path(sys.executable).parent)
    for root in roots:
        for candidate in (root / name, root / f"{name}.exe"):
            if candidate.exists():
                return str(candidate)
    return None


def ffmpeg_bin() -> str:
    exe = shutil.which("ffmpeg") or _bundled("ffmpeg")
    if not exe:
        raise FFmpegError("ffmpeg not found on PATH or bundled with the app")
    return exe


def ffprobe_bin() -> str:
    exe = shutil.which("ffprobe") or _bundled("ffprobe")
    if not exe:
        raise FFmpegError("ffprobe not found on PATH or bundled with the app")
    return exe


@dataclass(frozen=True)
class MediaInfo:
    duration: float
    has_video: bool
    has_audio: bool


def probe(path: str | Path) -> MediaInfo:
    """Return duration and stream presence for a media file."""
    cmd = [
        ffprobe_bin(),
        "-v", "error",
        "-print_format", "json",
        "-show_format",
        "-show_streams",
        str(path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise FFmpegError(proc.stderr.strip() or "ffprobe failed")
    data = json.loads(proc.stdout or "{}")
    duration = float(data.get("format", {}).get("duration") or 0.0)
    codec_types = {s.get("codec_type") for s in data.get("streams", [])}
    return MediaInfo(duration, "video" in codec_types, "audio" in codec_types)


@dataclass(frozen=True)
class VideoInfo:
    width: int
    height: int
    fps: float


def parse_frame_rate(value: str) -> float:
    """Parse an ffprobe frame-rate string like ``30000/1001`` into fps."""
    if not value or value == "0/0":
        return 0.0
    if "/" in value:
        num, den = value.split("/", 1)
        denominator = float(den)
        return float(num) / denominator if denominator else 0.0
    return float(value)


def probe_video(path: str | Path) -> VideoInfo:
    """Return width, height and fps of the first video stream."""
    cmd = [
        ffprobe_bin(),
        "-v", "error",
        "-select_streams", "v:0",
        "-print_format", "json",
        "-show_streams",
        str(path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise FFmpegError(proc.stderr.strip() or "ffprobe failed")
    streams = json.loads(proc.stdout or "{}").get("streams", [])
    if not streams:
        raise FFmpegError(f"no video stream in {path}")
    stream = streams[0]
    return VideoInfo(
        int(stream.get("width") or 0),
        int(stream.get("height") or 0),
        parse_frame_rate(stream.get("avg_frame_rate") or "0/0"),
    )


def run_ffmpeg(args: Sequence[str]) -> None:
    """Run FFmpeg with the given arguments, raising on failure."""
    cmd = [ffmpeg_bin(), "-hide_banner", "-y", *args]
    proc = subprocess.run(cmd, capture_output=True, text=True)
    if proc.returncode != 0:
        raise FFmpegError(proc.stderr.strip() or "ffmpeg failed")


def build_concat_filter(segments: Sequence[tuple[float, float]], has_audio: bool = True) -> str:
    """Build a ``filter_complex`` that keeps only the given time ranges.

    Each ``(start, end)`` segment is trimmed and reset to PTS 0, then all
    segments are concatenated into a single video (and audio) stream.
    """
    if not segments:
        raise ValueError("segments must not be empty")

    parts: list[str] = []
    concat_inputs: list[str] = []
    for i, (start, end) in enumerate(segments):
        if end <= start:
            raise ValueError(f"invalid segment {i}: {start}-{end}")
        parts.append(
            f"[0:v]trim=start={start:.3f}:end={end:.3f},setpts=PTS-STARTPTS[v{i}]"
        )
        concat_inputs.append(f"[v{i}]")
        if has_audio:
            parts.append(
                f"[0:a]atrim=start={start:.3f}:end={end:.3f},asetpts=PTS-STARTPTS[a{i}]"
            )
            concat_inputs.append(f"[a{i}]")

    stream_spec = "v=1:a=1" if has_audio else "v=1"
    outputs = "[vout][aout]" if has_audio else "[vout]"
    parts.append(f"{''.join(concat_inputs)}concat=n={len(segments)}:{stream_spec}{outputs}")
    return ";".join(parts)


def cut_segments(
    src: str | Path,
    dst: str | Path,
    segments: Sequence[tuple[float, float]],
    has_audio: bool = True,
) -> None:
    """Render ``src`` keeping only ``segments`` and writing the result to ``dst``."""
    filter_complex = build_concat_filter(segments, has_audio)
    args = ["-i", str(src), "-filter_complex", filter_complex, "-map", "[vout]"]
    if has_audio:
        args += ["-map", "[aout]"]
    args += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20"]
    if has_audio:
        args += ["-c:a", "aac", "-b:a", "192k"]
    args += [str(dst)]
    run_ffmpeg(args)
