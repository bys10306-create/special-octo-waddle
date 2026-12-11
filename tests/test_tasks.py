"""Task tests that mock FFmpeg: no binary and no models required."""
from unittest import mock

from engine.core import ffmpeg as ffmpeg_core
from engine.core.ffmpeg import MediaInfo
from engine.tasks import silence


def test_detect_silence_parses_ffmpeg_output(monkeypatch):
    monkeypatch.setattr(silence, "probe", lambda path: MediaInfo(10.0, True, True))
    monkeypatch.setattr(silence, "ffmpeg_bin", lambda: "ffmpeg")
    stderr = (
        "[silencedetect @ 0x1] silence_start: 1.0\n"
        "[silencedetect @ 0x1] silence_end: 2.0 | silence_duration: 1.0\n"
    )
    monkeypatch.setattr(silence.subprocess, "run", lambda *a, **k: mock.Mock(stderr=stderr))
    assert silence.detect_silence("video.mp4") == [silence.Interval(1.0, 2.0)]


def test_detect_silence_without_audio(monkeypatch):
    monkeypatch.setattr(silence, "probe", lambda path: MediaInfo(10.0, True, False))
    assert silence.detect_silence("video.mp4") == []


def test_cut_segments_builds_ffmpeg_command(monkeypatch):
    captured: dict = {}

    def fake_run(args):
        captured["args"] = list(args)

    monkeypatch.setattr(ffmpeg_core, "run_ffmpeg", fake_run)
    ffmpeg_core.cut_segments("in.mp4", "out.mp4", [(0.0, 1.0), (2.0, 3.0)], has_audio=True)

    args = captured["args"]
    assert "-filter_complex" in args
    filt = args[args.index("-filter_complex") + 1]
    assert "concat=n=2:v=1:a=1" in filt
    assert "[aout]" in args
    assert args[-1] == "out.mp4"
