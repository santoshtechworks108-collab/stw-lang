"""Module Manager for selective module loading in STW Lang 2.0."""

from __future__ import annotations

from importlib import import_module
from typing import Any

from stw_lang.errors import STWError

CANONICAL_MODULE_NAMES = {
    "stwoperations": "stwOperations",
    "stwoperation": "stwOperations",
    "stwweboperations": "stwWebOperations",
    "stwweboperation": "stwWebOperations",
    "stwpdfoperations": "stwPDFOperations",
    "stwpdfoperation": "stwPDFOperations",
    "stwstudyspace": "stwStudySpace",
    "stwjokes": "stwJokes",
    "stwjoke": "stwJokes",
}

MODULE_TYPES = {
    "stwOperations": ("operations", "STWOperations"),
    "stwWebOperations": ("web_operations", "STWWebOperations"),
    "stwPDFOperations": ("pdf_operations", "STWPDFOperations"),
    "stwStudySpace": ("study_space", "STWStudySpace"),
    "stwJokes": ("jokes", "STWJokes"),
}


class ModuleManager:
    """Manages available and loaded STW modules for selective loading."""

    def __init__(self) -> None:
        self.available_modules = tuple(MODULE_TYPES)
        self.loaded_modules: dict[str, Any] = {}
        self._instances: dict[str, Any] = {}

    def normalize_name(self, name: str) -> str:
        clean = name.strip().lower()
        if clean in CANONICAL_MODULE_NAMES:
            return CANONICAL_MODULE_NAMES[clean]
        for key in self.available_modules:
            if key.lower() == clean:
                return key
        return name.strip()

    def _get_or_create(self, canonical: str) -> Any:
        module = self._instances.get(canonical)
        if module is None:
            module_path, class_name = MODULE_TYPES[canonical]
            module_class = getattr(import_module(f"stw_lang.modules.{module_path}"), class_name)
            module = module_class()
            self._instances[canonical] = module
        return module

    def load_module(self, name: str, runtime: Any = None) -> Any:
        canonical = self.normalize_name(name)
        if canonical not in self.available_modules:
            raise STWError(f"Unknown module '{name}'. Supported modules: {list(self.available_modules)}")

        module = self._get_or_create(canonical)
        module.load(runtime)
        self.loaded_modules[canonical] = module
        return module

    def is_module_loaded(self, name: str) -> bool:
        canonical = self.normalize_name(name)
        return canonical in self.loaded_modules

    def get_module(self, name: str) -> Any | None:
        canonical = self.normalize_name(name)
        if canonical not in self.available_modules:
            return None
        return self.loaded_modules.get(canonical) or self._get_or_create(canonical)

    def list_loaded(self) -> list[str]:
        return list(self.loaded_modules.keys())