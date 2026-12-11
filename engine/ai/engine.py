"""Accelerator discovery with graceful fallback.

The same code runs on a weak laptop (CPU) and a future GPU workstation; only
the available backend changes.
"""
from __future__ import annotations

from engine.ai.backends.base import AIBackend, Device
from engine.ai.backends.cpu import CpuBackend
from engine.ai.backends.cuda import CudaBackend
from engine.ai.backends.directml import DirectMlBackend

# Preference order: CUDA > DirectML > CPU.
_BACKENDS: tuple[type[AIBackend], ...] = (CudaBackend, DirectMlBackend, CpuBackend)


class AIEngine:
    """Selects the best available compute backend once per process."""

    def __init__(self, backends: list[AIBackend] | None = None) -> None:
        self._backends = backends if backends is not None else [b() for b in _BACKENDS]
        self._selected: AIBackend | None = None

    @property
    def available(self) -> list[AIBackend]:
        return [b for b in self._backends if b.is_available()]

    def select(self, preferred: Device | None = None) -> AIBackend:
        """Pick ``preferred`` if usable, else the first available, else CPU."""
        if preferred is not None:
            for backend in self._backends:
                if backend.device == preferred and backend.is_available():
                    self._selected = backend
                    return backend
        for backend in self.available:
            self._selected = backend
            return backend
        self._selected = CpuBackend()
        return self._selected

    @property
    def selected(self) -> AIBackend:
        return self._selected or self.select()

    def onnx_providers(self) -> list[str]:
        return self.selected.onnx_providers()


def get_engine() -> AIEngine:
    return AIEngine()
