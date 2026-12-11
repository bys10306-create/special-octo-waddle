"""Generate a simple 1024x1024 PNG app icon for Tauri.

Runs in CI (or on any machine with Pillow); never on the dev laptop.
"""
from __future__ import annotations

import sys
from pathlib import Path

from PIL import Image, ImageDraw

SIZE = 1024
BG = (15, 17, 21, 255)
ACCENT = (79, 140, 255, 255)


def make_icon(path: str | Path) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)

    img = Image.new("RGBA", (SIZE, SIZE), BG)
    draw = ImageDraw.Draw(img)

    margin = 170
    draw.ellipse((margin, margin, SIZE - margin, SIZE - margin), outline=ACCENT, width=52)
    draw.polygon([(410, 330), (410, 694), (720, 512)], fill=ACCENT)

    img.save(target)
    return target


if __name__ == "__main__":
    out = sys.argv[1] if len(sys.argv) > 1 else "icon-source.png"
    print(make_icon(out))
