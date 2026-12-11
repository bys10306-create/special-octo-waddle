"""Proxy media generation for weak machines.

Editing a lightweight proxy keeps the UI responsive on low-end hardware while
the final render always uses the original file.
"""
from __future__ import annotations

from pathlib import Path

from engine.core.ffmpeg import probe, run_ffmpeg

PROXY_HEIGHT = 540


def proxy_path(src: str | Path, directory: str | Path | None = None) -> Path:
    """Return the conventional proxy path for ``src`` (``clip.proxy.mp4``)."""
    src = Path(src)
    base = Path(directory) if directory else src.parent
    return base / f"{src.stem}.proxy.mp4"


def make_proxy(
    src: str | Path,
    dst: str | Path | None = None,
    *,
    height: int = PROXY_HEIGHT,
) -> Path:
    """Downscale ``src`` to a fast-to-edit proxy and return its path."""
    info = probe(src)
    if not info.has_video:
        raise ValueError(f"no video stream in {src}")

    target = Path(dst) if dst else proxy_path(src)
    run_ffmpeg(
        [
            "-i", str(src),
            "-vf", f"scale=-2:{height}",
            "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
            "-c:a", "aac", "-b:a", "128k",
            str(target),
        ]
    )
    return target
