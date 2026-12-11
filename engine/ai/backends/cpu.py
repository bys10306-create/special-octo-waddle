"""CPU backend: always available, the universal fallback."""
from __future__ import annotations

from engine.ai.backends.base import AIBackend, Device


class CpuBackend(AIBackend):
    device = Device.CPU
    name = "CPU"

    def is_available(self) -> bool:
        return True

    def onnx_providers(self) -> list[str]:
        return ["CPUExecutionProvider"]
