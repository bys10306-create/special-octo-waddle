from pathlib import Path

from engine.core.proxy import proxy_path


def test_proxy_path_defaults_next_to_source():
    assert proxy_path(Path("videos/clip.mp4")) == Path("videos/clip.proxy.mp4")


def test_proxy_path_custom_directory():
    assert proxy_path(Path("videos/clip.mp4"), Path("cache")) == Path("cache/clip.proxy.mp4")
