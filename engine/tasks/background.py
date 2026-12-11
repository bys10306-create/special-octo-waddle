"""Background removal / matting behind the AIEngine abstraction.

Heavy task: no model is bundled. You supply an ONNX matting model (MODNet,
u2net-portrait, ...). Inference runs through the providers chosen by
``AIEngine``, so the same code uses CPU today and CUDA/DirectML on a future
GPU machine.

The pipeline streams raw frames between two FFmpeg processes, so it never
loads the whole video into memory -- important on a weak machine.
"""
from __future__ import annotations

import subprocess
from dataclasses import dataclass

from engine.ai.engine import get_engine
from engine.core.ffmpeg import ffmpeg_bin, probe_video


@dataclass(frozen=True)
class MattingModel:
    """How to feed a specific ONNX matting model."""

    path: str
    input_name: str = "input"
    output_name: str = "output"
    input_size: tuple[int, int] = (512, 512)  # (height, width)
    layout: str = "nchw"                       # "nchw" or "nhwc"
    mean: tuple[float, float, float] = (0.0, 0.0, 0.0)
    std: tuple[float, float, float] = (1.0, 1.0, 1.0)


def onnx_providers() -> list[str]:
    return get_engine().onnx_providers()


def is_available() -> bool:
    """True when numpy and onnxruntime are installed."""
    try:
        import numpy  # noqa: F401
        import onnxruntime  # noqa: F401
    except Exception:
        return False
    return True


def load_session(model: MattingModel):
    """Create an ONNX Runtime session using the AIEngine providers."""
    import onnxruntime as ort

    return ort.InferenceSession(model.path, providers=onnx_providers())


def _resize_nearest(frame, size: tuple[int, int]):
    """Resize an HxW or HxWxC array to ``(height, width)`` (nearest neighbour)."""
    import numpy as np

    height, width = size
    src_h, src_w = frame.shape[:2]
    if (src_h, src_w) == (height, width):
        return frame
    rows = (np.arange(height) * src_h // height).clip(0, src_h - 1)
    cols = (np.arange(width) * src_w // width).clip(0, src_w - 1)
    return frame[rows][:, cols]


def _to_input(frame, model: MattingModel):
    """HxWx3 uint8 -> normalized float32 tensor for the model."""
    import numpy as np

    resized = _resize_nearest(frame, model.input_size).astype(np.float32) / 255.0
    mean = np.array(model.mean, dtype=np.float32)
    std = np.array(model.std, dtype=np.float32)
    resized = (resized - mean) / std
    if model.layout == "nchw":
        return np.transpose(resized, (2, 0, 1))[None]
    return resized[None]


def _alpha_from_output(output):
    """Reduce a model output to a 2D alpha map in [0, 1]."""
    import numpy as np

    arr = np.squeeze(np.asarray(output, dtype=np.float32))
    if arr.ndim == 3:
        arr = arr[0] if arr.shape[0] == 1 else arr[..., 0]
    return np.clip(arr, 0.0, 1.0)


def _composite(frame, alpha, background: tuple[int, int, int]):
    """Blend an HxWx3 frame over ``background`` using an HxW alpha map."""
    import numpy as np

    a = alpha[..., None]
    fg = frame.astype(np.float32)
    bg = np.array(background, dtype=np.float32)
    return (fg * a + bg * (1.0 - a)).clip(0, 255).astype(np.uint8)


def _rgba(frame, alpha):
    """Attach an HxW alpha map as the 4th channel (uint8 RGBA)."""
    import numpy as np

    a = (alpha * 255.0).clip(0, 255).astype(np.uint8)[..., None]
    return np.concatenate([frame, a], axis=-1)


def remove_background(
    src: str,
    dst: str,
    model: MattingModel,
    *,
    background: tuple[int, int, int] | None = None,
) -> dict:
    """Render ``src`` with its background removed.

    ``background=None`` keeps alpha (WebM / VP9). Otherwise the subject is
    composited over the given RGB color (MP4 / H.264).
    """
    import numpy as np

    info = probe_video(src)
    width, height = info.width, info.height
    fps = info.fps or 25.0
    if not width or not height:
        raise ValueError(f"could not read video size of {src}")

    session = load_session(model)

    decode = subprocess.Popen(
        [
            ffmpeg_bin(), "-hide_banner", "-loglevel", "error", "-i", str(src),
            "-f", "rawvideo", "-pix_fmt", "rgb24", "-",
        ],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    )

    with_alpha = background is None
    pixel_format = "rgba" if with_alpha else "rgb24"
    encoder = [
        ffmpeg_bin(), "-hide_banner", "-loglevel", "error", "-y",
        "-f", "rawvideo", "-pix_fmt", pixel_format, "-s", f"{width}x{height}",
        "-r", f"{fps}", "-i", "-",
        "-i", str(src),
        "-map", "0:v", "-map", "1:a?",
    ]
    if with_alpha:
        encoder += ["-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-b:v", "0", "-crf", "30", "-c:a", "libopus"]
    else:
        encoder += ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", "-c:a", "aac"]
    encoder.append(str(dst))

    encode = subprocess.Popen(encoder, stdin=subprocess.PIPE, stderr=subprocess.DEVNULL)

    frame_bytes = width * height * 3
    frames = 0
    try:
        while True:
            raw = decode.stdout.read(frame_bytes)
            if len(raw) < frame_bytes:
                break
            frame = np.frombuffer(raw, dtype=np.uint8).reshape(height, width, 3)

            tensor = _to_input(frame, model)
            outputs = session.run([model.output_name], {model.input_name: tensor})
            alpha = _alpha_from_output(outputs[0])
            if alpha.shape != (height, width):
                alpha = _resize_nearest(alpha, (height, width))

            payload = _rgba(frame, alpha) if with_alpha else _composite(frame, alpha, background)
            encode.stdin.write(payload.tobytes())
            frames += 1
    finally:
        if decode.stdout:
            decode.stdout.close()
        decode.wait()
        if encode.stdin:
            encode.stdin.close()
        encode.wait()

    return {"output": str(dst), "frames": frames}
