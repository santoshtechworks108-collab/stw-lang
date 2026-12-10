"""Opt-in first-run setup helpers for a packaged Windows executable."""

from __future__ import annotations

import os
from pathlib import Path
import sys

from rich.console import Console

from stw_lang.doctor.installers import add_user_path, install_python, python_available
from stw_lang.errors import STWError


def initialize(console: Console, executable_dir: Path | None = None) -> None:
    """Offer optional PATH and Python setup; never change the machine-wide PATH."""
    if os.name != "nt":
        return
    executable_dir = executable_dir or Path(sys.executable).resolve().parent
    answer = console.input("[bold cyan]Add STW Lang to your user PATH? [Y/N]: [/bold cyan]").strip().lower()
    if answer == "y":
        add_user_path(executable_dir)
        console.print("[green]STW Lang was added to your user PATH.[/green]")
    if not python_available():
        answer = console.input(
            "Python runtime is not detected on this system. "
            "Do you want to download and set it up automatically right now? [Y/N]: "
        ).strip().lower()
        if answer == "y":
            install_python(console)


def maybe_initialize(console: Console) -> None:
    """Run the setup prompt once per Windows user for frozen executables."""
    if os.name != "nt" or not getattr(sys, "frozen", False):
        return
    app_data = Path(os.environ.get("LOCALAPPDATA", Path.home()))
    marker = app_data / "STW Lang" / "setup-complete"
    if marker.is_file():
        return
    initialize(console)
    try:
        marker.parent.mkdir(parents=True, exist_ok=True)
        marker.write_text("1", encoding="ascii")
    except OSError as exc:
        raise STWError(f"Could not save first-run setup status: {exc}") from exc
