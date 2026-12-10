"""Backend-independent application model for STW desktop and future targets."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from stw_lang.ast_nodes import ASTNode, ProgramNode
from stw_lang.errors import STWError


@dataclass
class Component:
    identifier: str
    kind: str
    text: str
    binding: str | None = None
    input_type: str = "TEXT"
    choices: list[str] = field(default_factory=list)
    position: str = ""
    default_value: Any = None
    line: int = 1


class ComponentRegistry:
    def __init__(self) -> None:
        self._components: dict[str, Component] = {}

    def add(self, component: Component, line: int) -> None:
        key = component.identifier.lower()
        if key in self._components:
            raise STWError(f"Component identifier '{component.identifier}' is already in use.", line=line)
        self._components[key] = component

    def get(self, identifier: str, line: int = 1) -> Component:
        component = self._components.get(identifier.lower())
        if component is None:
            raise STWError(f"Unknown application component '{identifier}'.", line=line)
        return component

    def values(self) -> list[Component]:
        return list(self._components.values())


@dataclass
class LayoutGroup:
    kind: str
    component_ids: list[str]
    columns: int = 1


class LayoutEngine:
    def __init__(self) -> None:
        self.groups: list[LayoutGroup] = []

    def add_group(self, kind: str, component_ids: list[str], columns: int, line: int) -> None:
        if kind not in ("list", "grid", "horizontal", "vertical"):
            raise STWError(f"Unsupported layout '{kind}'.", line=line)
        if columns < 1:
            raise STWError("Grid layouts must have at least one column.", line=line)
        self.groups.append(LayoutGroup(kind, component_ids, columns))


class ThemeEngine:
    """Reusable built-in palettes and live-effect presets."""

    THEMES = {
        "PRIMARY": {
            "background": "#f4f4f4", "foreground": "#202020", "accent": "#3478c8",
            "button": "#e7e7e7", "font": "Segoe UI", "padding": "6px",
        },
        "STANDARD": {
            "background": "#f6f8fb", "foreground": "#1d2939", "accent": "#2563eb",
            "button": "#e7efff", "font": "Segoe UI", "padding": "9px",
        },
        "FUTURISTIC": {
            "background": "#101426", "foreground": "#e7ecff", "accent": "#56e0ff",
            "button": "#202b49", "font": "Segoe UI", "padding": "10px",
        },
    }
    LIVE_EFFECTS = {"CELESTIAL", "NEON", "AURORA"}

    def __init__(self) -> None:
        self.name = "PRIMARY"
        self.effect: str | None = None

    def configure(self, name: str, effect: str | None, line: int) -> None:
        name = name.upper()
        if name not in self.THEMES:
            raise STWError(f"Unknown window theme '{name}'. Use PRIMARY, STANDARD, or FUTURISTIC.", line=line)
        if effect and effect.upper() not in self.LIVE_EFFECTS:
            raise STWError(f"Unknown live effect '{effect}'. Use CELESTIAL, NEON, or AURORA.", line=line)
        if effect and name != "FUTURISTIC":
            raise STWError("--LIVE effects are available with the FUTURISTIC theme.", line=line)
        self.name = name
        self.effect = effect.upper() if effect else None

    def stylesheet(self) -> str:
        palette = self.THEMES[self.name]
        accent = palette["accent"]
        if self.effect == "NEON":
            accent = "#ff42e6"
        elif self.effect == "AURORA":
            accent = "#56e0a7"
        return (
            f"QWidget {{ background: {palette['background']}; color: {palette['foreground']}; "
            f"font-family: '{palette['font']}'; }}"
            f"QPushButton, QLineEdit, QComboBox {{ padding: {palette['padding']}; "
            f"border: 1px solid {accent}; border-radius: 5px; }}"
            f"QPushButton {{ background: {palette['button']}; }}"
            f"QPushButton:hover {{ border: 2px solid {accent}; }}"
            f"QLabel {{ padding: 3px; }}"
        )


@dataclass
class EventHandler:
    component_id: str
    event: str
    body: list[ASTNode]
    line: int


class EventManager:
    def __init__(self) -> None:
        self.handlers: dict[tuple[str, str], EventHandler] = {}

    def register(self, handler: EventHandler, components: ComponentRegistry) -> None:
        if handler.component_id.lower() != "window":
            components.get(handler.component_id, handler.line)
        key = (handler.component_id.lower(), handler.event.lower())
        if key in self.handlers:
            raise STWError(
                f"An {handler.event.upper()} handler is already registered for '{handler.component_id}'.",
                line=handler.line,
            )
        self.handlers[key] = handler

    def dispatch(self, component_id: str, event: str, interpreter: Any) -> None:
        handler = self.handlers.get((component_id.lower(), event.lower()))
        if handler:
            interpreter.execute_ast(ProgramNode(line=handler.line, statements=handler.body))


@dataclass
class WindowManager:
    title: str | None = None
    size: tuple[int, int] | None = None
    autofit: bool = False

    def create(self, title: str) -> None:
        self.title = title

    def resize(self, width: int, height: int) -> None:
        self.size = (width, height)
        self.autofit = False


class ApplicationManager:
    """Collects STW application declarations and delegates rendering to a backend."""

    def __init__(self, backend: Any = None) -> None:
        self.backend = backend
        self.initialized = False
        self.window = WindowManager()
        self.device = "desktop"
        self.components = ComponentRegistry()
        self.layouts = LayoutEngine()
        self.themes = ThemeEngine()
        self.events = EventManager()
        self._generated_ids = 0

    def initialize(self) -> None:
        self.__init__(backend=self.backend)
        self.initialized = True

    def require_initialized(self, line: int) -> None:
        if not self.initialized:
            raise STWError("Call Stw.main() before declaring application elements.", line=line)

    def create_window(self, title: str, line: int) -> None:
        self.require_initialized(line)
        self.window.create(title)

    @property
    def title(self) -> str | None:
        return self.window.title

    @property
    def size(self) -> tuple[int, int] | None:
        return self.window.size

    @size.setter
    def size(self, value: tuple[int, int] | None) -> None:
        self.window.size = value

    @property
    def autofit(self) -> bool:
        return self.window.autofit

    @autofit.setter
    def autofit(self, value: bool) -> None:
        self.window.autofit = value

    def add_component(self, component: Component, line: int) -> None:
        self.require_initialized(line)
        self.components.add(component, line)

    def next_identifier(self, prefix: str) -> str:
        self._generated_ids += 1
        return f"{prefix}_{self._generated_ids}"

    def update_component(self, identifier: str, property_name: str, value: Any, line: int) -> None:
        component = self.components.get(identifier, line)
        if property_name.upper() != "TEXT":
            raise STWError(
                f"Unsupported property '{property_name}' for component '{identifier}'.",
                line=line,
            )
        if component.kind not in ("label", "button"):
            raise STWError(f"Component '{identifier}' does not support the TEXT property.", line=line)
        component.text = str(value)
        if self.backend:
            self.backend.set_component_property(identifier, "text", str(value))

    def run(self, interpreter: Any, line: int) -> Any:
        self.require_initialized(line)
        if not self.title:
            raise STWError("Create a window with CRT WINDOW before RUN APPLICATION.", line=line)
        if self.device != "desktop":
            raise STWError(
                f"The '{self.device}' application backend is not available yet; supported backend: desktop.",
                line=line,
            )
        if self.backend is None:
            from stw_lang.backends.pyside6 import PySide6Backend

            self.backend = PySide6Backend()
        try:
            return self.backend.run(self, interpreter)
        except STWError as exc:
            if exc.line is None:
                raise STWError(exc.raw_message, line=line) from exc
            raise

    def show_dialog(self, kind: str, message: str) -> None:
        if self.backend:
            self.backend.show_dialog(kind, message)
