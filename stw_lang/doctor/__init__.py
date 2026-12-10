"""Doctor and diagnostic utilities for STW Lang 2.0."""

from stw_lang.doctor.diagnostics import run_diagnostics
from stw_lang.doctor.fixer import run_doctor_fix
from stw_lang.doctor.installers import add_user_path, install_python, python_available

__all__ = [
    "run_diagnostics",
    "run_doctor_fix",
    "add_user_path",
    "install_python",
    "python_available",
]
