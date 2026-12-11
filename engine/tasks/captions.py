"""Speech-to-text captions using Whisper (via faster-whisper / CTranslate2)."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Caption:
    start: float
    end: float
    text: str


def transcribe(
    path: str,
    *,
    model_size: str = "base",
    language: str | None = None,
    device: str = "cpu",
    compute_type: str = "int8",
) -> tuple[str | None, list[Caption]]:
    """Transcribe ``path`` and return ``(detected_language, captions)``."""
    from faster_whisper import WhisperModel

    model = WhisperModel(model_size, device=device, compute_type=compute_type)
    segments, info = model.transcribe(str(path), language=language, vad_filter=True)
    captions = [Caption(s.start, s.end, s.text.strip()) for s in segments]
    return info.language, captions


def _timestamp(seconds: float) -> str:
    ms = int(round(seconds * 1000))
    hours, ms = divmod(ms, 3_600_000)
    minutes, ms = divmod(ms, 60_000)
    secs, ms = divmod(ms, 1000)
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{ms:03d}"


def to_srt(captions: list[Caption]) -> str:
    """Serialize captions to SubRip (SRT)."""
    lines: list[str] = []
    for index, caption in enumerate(captions, start=1):
        lines += [str(index), f"{_timestamp(caption.start)} --> {_timestamp(caption.end)}", caption.text, ""]
    return "\n".join(lines)
