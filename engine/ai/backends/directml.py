"""DirectML backend for Windows GPUs (AMD / Intel / NVIDIA).

Requires the ``onnxruntime-directml`` package instead of ``onnxruntime``.
"""
from __future__ import annotations

from engine.ai.backends.base import AIBackend, Device


class DirectMlBackend(AIBackend):
    device = Device.DIRECTML
    name = "DirectML"

    def is_available(self) -> bool:
        try:
            import onnxruntime as ort
        except Exception:
            return False
        return "DmlExecutionProvider" in ort.get_available_providers()

    def onnx_providers(self) -> list[str]:
        return ["DmlExecutionProvider", "CPUExecutionProvider"]
