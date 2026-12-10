"""Modules package for STW Lang 2.0."""

from importlib import import_module

__all__ = [
    "STWModule",
    "ModuleManager",
    "STWOperations",
    "STWWebOperations",
    "STWPDFOperations",
    "STWStudySpace",
]


def __getattr__(name: str):
    module_names = {
        "STWModule": "base",
        "ModuleManager": "manager",
        "STWOperations": "operations",
        "STWWebOperations": "web_operations",
        "STWPDFOperations": "pdf_operations",
        "STWStudySpace": "study_space",
    }
    if name not in module_names:
        raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
    return getattr(import_module(f"stw_lang.modules.{module_names[name]}"), name)
