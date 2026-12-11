"""Pure unit tests: no FFmpeg, no Whisper, no onnxruntime needed."""
from engine.ai.backends.cpu import CpuBackend
from engine.ai.engine import AIEngine
from engine.core import ffmpeg as ffmpeg_core
from engine.core.ffmpeg import build_concat_filter
from engine.tasks.silence import Interval, keep_intervals, parse_silencedetect


def test_bundled_binary_lookup(tmp_path, monkeypatch):
    fake = tmp_path / "ffmpeg.exe"
    fake.write_bytes(b"")
    monkeypatch.setattr(ffmpeg_core.sys, "executable", str(tmp_path / "python.exe"))
    assert ffmpeg_core._bundled("ffmpeg") == str(fake)


def test_parse_silencedetect():
    stderr = """
[silencedetect @ 0x1] silence_start: 1.5
[silencedetect @ 0x1] silence_end: 3.0 | silence_duration: 1.5
[silencedetect @ 0x1] silence_start: 10.0
[silencedetect @ 0x1] silence_end: 10.5 | silence_duration: 0.5
"""
    assert parse_silencedetect(stderr) == [Interval(1.5, 3.0), Interval(10.0, 10.5)]


def test_keep_intervals_inverts_silence():
    keeps = keep_intervals(
        10.0,
        [Interval(2.0, 4.0), Interval(6.0, 8.0)],
        padding=0.0,
        min_keep=0.0,
    )
    assert keeps == [Interval(0.0, 2.0), Interval(4.0, 6.0), Interval(8.0, 10.0)]


def test_keep_intervals_padding_merges_and_clamps():
    keeps = keep_intervals(10.0, [Interval(2.0, 2.2)], padding=0.2, min_keep=0.0)
    assert keeps[0].start == 0.0
    assert abs(keeps[1].start - 2.4) < 1e-9
    assert keeps[-1].end == 10.0


def test_keep_intervals_empty_duration():
    assert keep_intervals(0.0, [Interval(1.0, 2.0)]) == []


def test_build_concat_filter_with_audio():
    filt = build_concat_filter([(0.0, 1.0), (2.0, 3.5)], has_audio=True)
    assert "[0:v]trim=start=0.000:end=1.000" in filt
    assert "[0:a]atrim=start=2.000:end=3.500" in filt
    assert "concat=n=2:v=1:a=1[vout][aout]" in filt


def test_build_concat_filter_video_only():
    filt = build_concat_filter([(0.0, 1.0)], has_audio=False)
    assert "concat=n=1:v=1[vout]" in filt
    assert "atrim" not in filt


def test_ai_engine_falls_back_to_cpu():
    engine = AIEngine(backends=[CpuBackend()])
    assert engine.select().device.value == "cpu"
    assert engine.onnx_providers() == ["CPUExecutionProvider"]
