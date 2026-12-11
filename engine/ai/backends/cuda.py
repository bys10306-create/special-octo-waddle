"""NVIDIA CUDA backend (optional, detected at runtime)."""
from __future__ import annotations

from engine.ai.backends.base import AIBackend, Device


class CudaBackend(AIBackend):
    device = Device.CUDA
    name = "CUDA"

    def is_available(self) -> bool:
        try:
            import onnxruntime as ort
        except Exception:
            return False
        return "CUDAExecutionProvider" in ort.get_available_providers()

    def onnx_providers(self) -> list[str]:
        return ["CUDAExecutionProvider", "CPUExecutionProvider"]

    def whisper_device(self) -> str:
        return "cuda"

    def whisper_compute_type(self) -> str:
        return "float16"
