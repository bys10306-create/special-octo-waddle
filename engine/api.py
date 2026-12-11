"""Local HTTP API consumed by the Tauri UI (127.0.0.1 only)."""
from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from engine.ai.engine import get_engine
from engine.core import ffmpeg
from engine.core import proxy as proxy_core
from engine.tasks import captions as captions_task
from engine.tasks import scenes as scenes_task
from engine.tasks import silence as silence_task

app = FastAPI(title="AI Video Editor Engine", version="0.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

engine = get_engine()


class MediaRequest(BaseModel):
    path: str = Field(..., description="Absolute path to the media file")


class SilenceRequest(MediaRequest):
    noise_db: float = -35.0
    min_silence: float = 0.5
    padding: float = 0.15


class CutSilenceRequest(SilenceRequest):
    output: str = Field(..., description="Absolute path for the rendered output")


class ScenesRequest(MediaRequest):
    threshold: float = 27.0
    min_scene_len: int = 15


class CaptionsRequest(MediaRequest):
    model_size: str = "base"
    language: str | None = None


class SrtRequest(CaptionsRequest):
    output: str = Field(..., description="Absolute path for the .srt file")


class ProxyRequest(MediaRequest):
    output: str | None = None
    height: int = 540


@app.get("/api/health")
def health() -> dict:
    backend = engine.selected
    return {
        "status": "ok",
        "device": backend.device.value,
        "backend": backend.name,
        "onnx_providers": backend.onnx_providers(),
    }


def _existing(path: str) -> Path:
    p = Path(path)
    if not p.exists():
        raise HTTPException(status_code=404, detail=f"file not found: {path}")
    return p


@app.post("/api/media/info")
def media_info(req: MediaRequest) -> dict:
    info = ffmpeg.probe(_existing(req.path))
    return {"duration": info.duration, "has_video": info.has_video, "has_audio": info.has_audio}


@app.post("/api/silence")
def silence(req: SilenceRequest) -> dict:
    p = _existing(req.path)
    silences = silence_task.detect_silence(str(p), noise_db=req.noise_db, min_silence=req.min_silence)
    keeps = silence_task.keep_intervals(ffmpeg.probe(p).duration, silences, padding=req.padding)
    return {
        "silences": [{"start": s.start, "end": s.end} for s in silences],
        "keep": [{"start": k.start, "end": k.end} for k in keeps],
    }


@app.post("/api/silence/cut")
def cut_silence(req: CutSilenceRequest) -> dict:
    p = _existing(req.path)
    info = ffmpeg.probe(p)
    silences = silence_task.detect_silence(str(p), noise_db=req.noise_db, min_silence=req.min_silence)
    keeps = silence_task.keep_intervals(info.duration, silences, padding=req.padding)
    segments = [(k.start, k.end) for k in keeps]
    if not segments:
        raise HTTPException(status_code=422, detail="nothing left after removing silence")
    ffmpeg.cut_segments(p, req.output, segments, has_audio=info.has_audio)
    return {"output": req.output, "segments": len(segments)}


@app.post("/api/scenes")
def scenes(req: ScenesRequest) -> dict:
    result = scenes_task.detect_scenes(str(_existing(req.path)), threshold=req.threshold, min_scene_len=req.min_scene_len)
    return {"scenes": [{"start": s.start, "end": s.end} for s in result]}


def _transcribe(req: CaptionsRequest) -> tuple[str | None, list[captions_task.Caption]]:
    backend = engine.selected
    return captions_task.transcribe(
        str(_existing(req.path)),
        model_size=req.model_size,
        language=req.language,
        device=backend.whisper_device(),
        compute_type=backend.whisper_compute_type(),
    )


@app.post("/api/captions")
def captions(req: CaptionsRequest) -> dict:
    language, caps = _transcribe(req)
    return {
        "language": language,
        "segments": [{"start": c.start, "end": c.end, "text": c.text} for c in caps],
        "srt": captions_task.to_srt(caps),
    }


@app.post("/api/captions/srt")
def captions_srt(req: SrtRequest) -> dict:
    language, caps = _transcribe(req)
    Path(req.output).write_text(captions_task.to_srt(caps), encoding="utf-8")
    return {"output": req.output, "language": language, "segments": len(caps)}


@app.post("/api/proxy")
def make_proxy(req: ProxyRequest) -> dict:
    out = proxy_core.make_proxy(_existing(req.path), req.output, height=req.height)
    return {"output": str(out)}
