"""PySide6 desktop application backend."""

from __future__ import annotations

from typing import Any

from stw_lang.errors import STWError


class PySide6Backend:
    def __init__(self) -> None:
        self._widgets: dict[str, Any] = {}
        self._application: Any = None
        self._window: Any = None
        self._interpreter: Any = None
        self._model: Any = None
        self._qt: dict[str, Any] = {}

    def run(self, application: Any, interpreter: Any) -> int:
        try:
            from PySide6.QtCore import Qt
            from PySide6.QtGui import QDoubleValidator, QIntValidator
            from PySide6.QtWidgets import (
                QApplication, QCheckBox, QComboBox, QGridLayout, QHBoxLayout,
                QLabel, QLineEdit, QMainWindow, QMessageBox, QPushButton,
                QVBoxLayout, QWidget,
            )
        except ImportError as exc:
            raise STWError(
                "The desktop application backend requires PySide6. Install it with "
                "'python -m pip install stw-lang[desktop]'."
            ) from exc

        self._qt = {
            "Qt": Qt, "QCheckBox": QCheckBox, "QComboBox": QComboBox,
            "QGridLayout": QGridLayout, "QHBoxLayout": QHBoxLayout,
            "QDoubleValidator": QDoubleValidator, "QIntValidator": QIntValidator,
            "QLabel": QLabel, "QLineEdit": QLineEdit, "QMessageBox": QMessageBox,
            "QPushButton": QPushButton, "QVBoxLayout": QVBoxLayout, "QWidget": QWidget,
        }
        self._application = QApplication.instance() or QApplication([])
        self._interpreter = interpreter
        self._model = application
        backend = self

        class ApplicationWindow(QMainWindow):
            def closeEvent(self, event: Any) -> None:
                try:
                    backend._dispatch("window", "close")
                finally:
                    event.accept()

        self._window = ApplicationWindow()
        self._window.setWindowTitle(application.title)
        central = QWidget()
        layout = QVBoxLayout(central)
        self._window.setCentralWidget(central)
        self._widgets.clear()
        self._create_widgets(application)
        self._populate_layout(application, layout)
        self._window.setStyleSheet(application.themes.stylesheet())

        if application.size:
            self._window.resize(*application.size)
        if application.autofit:
            self._window.adjustSize()
            screen = self._window.screen() or self._application.primaryScreen()
            if screen:
                available = screen.availableGeometry()
                self._window.resize(
                    min(self._window.width(), available.width()),
                    min(self._window.height(), available.height()),
                )

        self._window.show()
        return self._application.exec()

    def _create_widgets(self, application: Any) -> None:
        qt = self._qt
        for component in application.components.values():
            if component.kind == "label":
                widget = qt["QLabel"](component.text)
            elif component.kind == "button":
                widget = qt["QPushButton"](component.text)
            elif component.kind == "input":
                widget = qt["QLineEdit"]()
                widget.setPlaceholderText(component.text)
                if component.default_value is not None:
                    widget.setText(str(component.default_value))
                if component.input_type == "PASSWORD":
                    widget.setEchoMode(qt["QLineEdit"].EchoMode.Password)
                elif component.input_type == "INTEGER":
                    widget.setValidator(qt["QIntValidator"](widget))
                elif component.input_type == "NUMBER":
                    widget.setValidator(qt["QDoubleValidator"](widget))
            elif component.kind == "checkbox":
                widget = qt["QCheckBox"](component.text)
            elif component.kind == "dropdown":
                widget = qt["QComboBox"]()
                widget.addItems(component.choices)
            else:
                raise STWError(f"Unsupported desktop component type '{component.kind}'.")
            widget.setObjectName(component.identifier)
            self._widgets[component.identifier.lower()] = widget
            self._connect_component_events(component, widget)

    def _connect_component_events(self, component: Any, widget: Any) -> None:
        event_manager = self._model.events
        if component.kind == "button":
            widget.clicked.connect(lambda checked=False, name=component.identifier: self._dispatch(name, "click"))
        elif component.kind == "input":
            signal = widget.editingFinished if component.input_type in ("INTEGER", "NUMBER") else widget.textChanged
            signal.connect(lambda *args, name=component.identifier: self._dispatch(name, "change"))
        elif component.kind == "checkbox":
            widget.stateChanged.connect(lambda state, name=component.identifier: self._dispatch(name, "change"))
        elif component.kind == "dropdown":
            widget.currentTextChanged.connect(lambda value, name=component.identifier: self._dispatch(name, "change"))
        if component.kind not in ("button", "input", "checkbox", "dropdown"):
            if any(key[0] == component.identifier.lower() for key in event_manager.handlers):
                raise STWError(
                    f"Component '{component.identifier}' does not support registered events.",
                    line=component.line,
                )

    def _populate_layout(self, application: Any, layout: Any) -> None:
        qt = self._qt
        grouped: set[str] = set()
        for group in application.layouts.groups:
            if group.kind in ("list", "vertical"):
                group_layout = qt["QVBoxLayout"]()
            elif group.kind == "horizontal":
                group_layout = qt["QHBoxLayout"]()
            else:
                group_layout = qt["QGridLayout"]()
            for index, identifier in enumerate(group.component_ids):
                widget = self._widgets[identifier.lower()]
                if group.kind in ("list", "vertical", "horizontal"):
                    group_layout.addWidget(widget)
                else:
                    group_layout.addWidget(widget, index // group.columns, index % group.columns)
                grouped.add(identifier.lower())
            container = qt["QWidget"]()
            container.setLayout(group_layout)
            layout.addWidget(container)

        for component in application.components.values():
            key = component.identifier.lower()
            if key not in grouped:
                self._add_positioned(layout, self._widgets[key], component.position)

    def _add_positioned(self, layout: Any, widget: Any, position: str) -> None:
        if position == "CENTER":
            layout.addStretch(1)
            layout.addWidget(widget, alignment=self._qt["Qt"].AlignmentFlag.AlignHCenter)
            layout.addStretch(1)
        else:
            layout.addWidget(widget)

    def _dispatch(self, identifier: str, event: str) -> None:
        if (identifier.lower(), event.lower()) not in self._model.events.handlers:
            return
        try:
            self._sync_values()
            self._model.events.dispatch(identifier, event, self._interpreter)
        except STWError as exc:
            self.show_dialog("error", str(exc))

    def _sync_values(self) -> None:
        for component in self._model.components.values():
            if not component.binding:
                continue
            widget = self._widgets[component.identifier.lower()]
            if component.kind == "input":
                value: Any = widget.text()
                if component.input_type in ("INTEGER", "NUMBER"):
                    try:
                        value = int(value) if component.input_type == "INTEGER" else float(value)
                    except ValueError as exc:
                        raise STWError(
                            f"Input '{component.binding}' must contain a valid {component.input_type.lower()}.",
                            line=component.line,
                        ) from exc
            elif component.kind == "checkbox":
                value = widget.isChecked()
            elif component.kind == "dropdown":
                value = widget.currentText()
            else:
                continue
            self._interpreter.runtime.current_env.set(component.binding, value)

    def set_component_property(self, identifier: str, property_name: str, value: Any) -> None:
        widget = self._widgets.get(identifier.lower())
        if widget is None:
            return
        if property_name == "text":
            if isinstance(widget, self._qt["QLabel"]):
                widget.setText(value)
            elif isinstance(widget, self._qt["QPushButton"]):
                widget.setText(value)

    def show_dialog(self, kind: str, message: str) -> None:
        if not self._qt:
            return
        box = self._qt["QMessageBox"]
        if kind == "warning":
            box.warning(self._window, "STW", message)
        elif kind == "error":
            box.critical(self._window, "STW", message)
        else:
            box.information(self._window, "STW", message)

    def ask(self, prompt: str) -> bool:
        if not self._qt:
            raise STWError("Native application dialogs are available only after the desktop backend starts.")
        return self._qt["QMessageBox"].question(
            self._window, "STW", prompt,
            self._qt["QMessageBox"].StandardButton.Yes | self._qt["QMessageBox"].StandardButton.No,
        ) == self._qt["QMessageBox"].StandardButton.Yes
