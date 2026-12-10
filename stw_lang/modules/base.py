"""Base module interface for STW Lang 2.0."""

from __future__ import annotations

from typing import Any


class STWModule:
    """Base class for all STW Lang 2.0 modules."""

    name: str = "BaseModule"
    description: str = "Base STW Module"

    def __init__(self) -> None:
        self.is_loaded: bool = False

    def load(self, runtime: Any) -> None:
        """Called when module is loaded into runtime context."""
        self.is_loaded = True

    def unload(self, runtime: Any) -> None:
        """Called when module is unloaded from runtime context."""
        self.is_loaded = False
