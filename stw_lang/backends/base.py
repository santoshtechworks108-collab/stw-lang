"""Contract implemented by STW application rendering backends."""

from __future__ import annotations

from typing import Any, Protocol


class ApplicationBackend(Protocol):
    def run(self, application: Any, interpreter: Any) -> Any: ...

    def set_component_property(self, identifier: str, property_name: str, value: Any) -> None: ...

    def show_dialog(self, kind: str, message: str) -> None: ...

    def ask(self, prompt: str) -> bool: ...
