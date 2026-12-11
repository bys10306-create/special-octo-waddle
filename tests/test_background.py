"""Pure helpers of the matting task (no model, no video, no onnxruntime)."""
import pytest

np = pytest.importorskip("numpy")

from engine.core.ffmpeg import parse_frame_rate  # noqa: E402
from engine.tasks import background  # noqa: E402


def test_parse_frame_rate():
    assert parse_frame_rate("30000/1001") == pytest.approx(29.97, rel=1e-3)
    assert parse_frame_rate("25/1") == 25.0
    assert parse_frame_rate("0/0") == 0.0
    assert parse_frame_rate("") == 0.0


def test_resize_nearest_identity():
    frame = np.zeros((4, 4, 3), dtype=np.uint8)
    assert background._resize_nearest(frame, (4, 4)) is frame


def test_resize_nearest_upscale():
    frame = np.array([[[0], [1]], [[2], [3]]], dtype=np.uint8)
    out = background._resize_nearest(frame, (4, 4))
    assert out.shape == (4, 4, 1)
    assert out[0, 0, 0] == 0
    assert out[3, 3, 0] == 3


def test_to_input_shape_and_range():
    model = background.MattingModel(path="x.onnx", input_size=(2, 2))
    frame = np.full((2, 2, 3), 255, dtype=np.uint8)
    tensor = background._to_input(frame, model)
    assert tensor.shape == (1, 3, 2, 2)
    assert tensor.dtype == np.float32
    assert tensor.max() == pytest.approx(1.0)


def test_to_input_nhwc():
    model = background.MattingModel(path="x.onnx", input_size=(2, 2), layout="nhwc")
    tensor = background._to_input(np.zeros((2, 2, 3), dtype=np.uint8), model)
    assert tensor.shape == (1, 2, 2, 3)


def test_alpha_from_output_clamps():
    out = np.array([[[-1.0, 0.5], [2.0, 0.25]]], dtype=np.float32)
    alpha = background._alpha_from_output(out)
    assert alpha.shape == (2, 2)
    assert alpha.min() == 0.0
    assert alpha.max() == 1.0


def test_composite_over_background():
    frame = np.full((2, 2, 3), 255, dtype=np.uint8)
    alpha = np.zeros((2, 2), dtype=np.float32)
    out = background._composite(frame, alpha, (0, 0, 0))
    assert out.shape == (2, 2, 3)
    assert out.max() == 0


def test_rgba_alpha_channel():
    frame = np.zeros((2, 2, 3), dtype=np.uint8)
    alpha = np.ones((2, 2), dtype=np.float32)
    out = background._rgba(frame, alpha)
    assert out.shape == (2, 2, 4)
    assert out[..., 3].max() == 255
