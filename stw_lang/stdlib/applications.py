"""Standard Library - Application launch and process management module for STW Lang 2.0."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from typing import Any

from stw_lang.errors import STWError


def open_app(app_name: str, args: list[str] | None = None) -> int:
    """Launch an external executable or application."""
    executable = shutil.which(app_name) or app_name
    cmd = [executable] + (args or [])
    try:
        if sys.platform == "win32":
            proc = subprocess.Popen(cmd, creationflags=subprocess.DETACHED_PROCESS)
        else:
            proc = subprocess.Popen(cmd)
        return proc.pid
    except OSError as exc:
        raise STWError(f"Could not launch application '{app_name}': {exc}") from exc


def close_app(app_name: str, confirm: bool = True, io_handler: Any = None) -> str:
    """Close/terminate application by process name."""
    if confirm and io_handler and hasattr(io_handler, "input"):
        ans = io_handler.input(f"Are you sure you want to CLOSE application '{app_name}'? [Y/N]: ")
        if ans.strip().lower() != "y":
            return f"CLOSE APP '{app_name}' cancelled by user."

    try:
        if sys.platform == "win32":
            exe_name = app_name if app_name.endswith(".exe") else f"{app_name}.exe"
            res = subprocess.run(["taskkill", "/F", "/IM", exe_name], capture_output=True, text=True, check=False)
            if res.returncode == 0:
                return f"Closed application '{app_name}'."
            return f"Could not find or close '{app_name}': {res.stderr.strip()}"
        else:
            res = subprocess.run(["pkill", "-f", app_name], capture_output=True, text=True, check=False)
            if res.returncode == 0:
                return f"Closed application '{app_name}'."
            return f"Could not find or close '{app_name}'."
    except Exception as exc:
        raise STWError(f"Error closing application '{app_name}': {exc}") from exc


def is_application_available(app_name: str) -> bool:
    """Check if an application is installed and available on PATH."""
    return shutil.which(app_name) is not None
