"""Installer and PATH configuration helpers for STW Lang 2.0."""

from __future__ import annotations

import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
try:
    import winreg
except ImportError:
    winreg = None

import requests
from rich.console import Console

from stw_lang.errors import STWError

PYTHON_VERSION = "3.14.5"
PYTHON_INSTALLER = (
    f"https://www.python.org/ftp/python/{PYTHON_VERSION}/python-{PYTHON_VERSION}-amd64.exe"
)


def python_available() -> bool:
    for name in ("python", "python3", "py"):
        executable = shutil.which(name)
        if not executable:
            continue
        try:
            result = subprocess.run(
                [executable, "--version"], capture_output=True, text=True, timeout=5, check=False
            )
        except (OSError, subprocess.TimeoutExpired):
            continue
        if result.returncode == 0:
            return True
    return False


def add_user_path(directory: Path) -> None:
    """Add an executable directory to the current user's PATH, without duplicates."""
    if winreg is None:
        raise STWError("User PATH configuration is available only on Windows.")
    directory = directory.resolve()
    key_path = r"Environment"
    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER, key_path, 0, winreg.KEY_READ | winreg.KEY_WRITE
        ) as key:
            try:
                current, value_type = winreg.QueryValueEx(key, "Path")
            except FileNotFoundError:
                current, value_type = "", winreg.REG_EXPAND_SZ
            entries = [item for item in current.split(os.pathsep) if item]
            normalized = {os.path.normcase(os.path.expandvars(item.rstrip("\\/"))) for item in entries}
            target = os.path.normcase(str(directory).rstrip("\\/"))
            if target not in normalized:
                entries.append(str(directory))
                winreg.SetValueEx(key, "Path", 0, value_type, os.pathsep.join(entries))
        os.environ["PATH"] = str(directory) + os.pathsep + os.environ.get("PATH", "")
    except OSError as exc:
        raise STWError(f"Could not update the current user's PATH: {exc}") from exc


def install_python(console: Console) -> None:
    installer = Path(tempfile.gettempdir()) / f"python-{PYTHON_VERSION}-amd64.exe"
    try:
        response = requests.get(PYTHON_INSTALLER, timeout=(10, 90), stream=True)
        response.raise_for_status()
        with installer.open("wb") as stream:
            for chunk in response.iter_content(chunk_size=1024 * 128):
                if chunk:
                    stream.write(chunk)
    except (requests.RequestException, OSError) as exc:
        raise STWError(f"Python could not be downloaded from python.org: {exc}") from exc
    console.print("[dim]Starting the official Python installer for the current user...[/dim]")
    try:
        completed = subprocess.run(
            [str(installer), "/quiet", "InstallAllUsers=0", "PrependPath=1", "Include_launcher=1"],
            check=False,
        )
    except OSError as exc:
        raise STWError(f"Could not start the Python installer: {exc}") from exc
    finally:
        installer.unlink(missing_ok=True)
    if completed.returncode != 0:
        raise STWError(f"The Python installer exited with code {completed.returncode}.")
    console.print("[green]Python setup completed.[/green]")
