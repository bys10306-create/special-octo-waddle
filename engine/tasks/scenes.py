"""Shot / scene boundary detection (PySceneDetect)."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Scene:
    start: float
    end: float

    def duration(self) -> float:
        return max(0.0, self.end - self.start)


def detect_scenes(
    path: str,
    *,
    threshold: float = 27.0,
    min_scene_len: int = 15,
) -> list[Scene]:
    """Split a video into scenes using content-based detection."""
    from scenedetect import ContentDetector, detect

    scene_list = detect(
        str(path),
        ContentDetector(threshold=threshold, min_scene_len=min_scene_len),
    )
    return [Scene(start.get_seconds(), end.get_seconds()) for start, end in scene_list]
