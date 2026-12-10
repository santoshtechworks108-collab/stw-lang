"""Automated repair and fix engine for STW DOCTOR --FIX."""

from __future__ import annotations

import importlib
import subprocess
import sys
from pathlib import Path

from rich.console import Console

from stw_lang.doctor.installers import add_user_path, python_available
from stw_lang.errors import STWError

REQUIRED_PACKAGES = [
    "beautifulsoup4",
    "prompt_toolkit",
    "reportlab",
    "requests",
    "rich",
]


def run_doctor_fix(console: Console | None = None) -> str:
    """Interactively diagnose and repair missing STW dependencies with user permission."""
    c = console or Console()
    c.print("[bold cyan]=== STW DOCTOR AUTOMATED FIX & REPAIR ===[/bold cyan]\n")

    proposed_actions = []

    # Check missing python packages
    missing_pkgs = []
    for pkg in REQUIRED_PACKAGES:
        try:
            mod_name = "bs4" if pkg == "beautifulsoup4" else pkg
            importlib.import_module(mod_name)
        except ImportError:
            missing_pkgs.append(pkg)

    if missing_pkgs:
        proposed_actions.append(f"Install missing Python packages via pip: {', '.join(missing_pkgs)}")

    # Check PATH
    py_scripts = Path(sys.executable).parent / "Scripts"
    proposed_actions.append(f"Ensure Python executable directory is added to User PATH: {py_scripts}")

    if not proposed_actions:
        return "No repairs needed. Environment is healthy and fully configured."

    c.print("[bold yellow]Proposed Repair Actions:[/bold yellow]")
    for idx, act in enumerate(proposed_actions, 1):
        c.print(f"  {idx}. {act}")
    c.print()

    answer = c.input("[bold cyan]Do you approve performing these repair actions now? [Y/N]: [/bold cyan]").strip().lower()
    if answer != "y":
        return "STW DOCTOR repair operation cancelled by user. No system changes were made."

    results = []
    if missing_pkgs:
        c.print("[dim]Installing missing packages via pip...[/dim]")
        try:
            cmd = [sys.executable, "-m", "pip", "install"] + missing_pkgs
            res = subprocess.run(cmd, capture_output=True, text=True, check=False)
            if res.returncode == 0:
                results.append(f"[✓] Installed python packages: {', '.join(missing_pkgs)}")
            else:
                results.append(f"[✗] Failed to install packages: {res.stderr.strip()}")
        except Exception as exc:
            results.append(f"[✗] Error installing packages: {exc}")

    try:
        add_user_path(py_scripts)
        results.append(f"[✓] Added user PATH entry: {py_scripts}")
    except Exception as exc:
        results.append(f"[!] PATH configuration note: {exc}")

    return "STW DOCTOR Repair Summary:\n" + "\n".join(results)
