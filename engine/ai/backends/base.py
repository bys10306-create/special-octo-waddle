"""Backend contract shared by every compute device."""
from __future__ import annotations

from abc import ABC, abstractmethod
from enum import Enum


class Device(str, Enum):
    CPU = "cpu"
    DIRECTML = "directml"
    CUDA = "cuda"


class AIBackend(ABC):
    """A compute device that can accelerate AI inference."""

    device: Device
    name: str

    @abstractmethod
    def is_available(self) -> bool:
        """Return True when this device can actually be used on this machine."""

    @abstractmethod
    def onnx_providers(self) -> list[str]:
        """ONNX Runtime execution providers, most preferred first."""

    def whisper_device(self) -> str:
        """Device string understood by faster-whisper / CTranslate2."""
        return "cpu"

    def whisper_compute_type(self) -> str:
        """CTranslate2 compute type (int8 is best for weak CPUs)."""
        return "int8"
