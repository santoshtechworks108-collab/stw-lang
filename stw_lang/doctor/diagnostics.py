"""Environment diagnostics and STW Doctor inspection engine for STW Lang 2.0."""

from __future__ import annotations

import importlib
import os
import platform
from pathlib import Path
import shutil
import subprocess
import sys

from stw_lang import __version__, __author__


def _check_cmd(cmd: list[str]) -> tuple[bool, str]:
    executable = shutil.which(cmd[0])
    if not executable:
        return False, "Not Installed / Not on PATH"
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=5, check=False)
        if res.returncode == 0:
            out = (res.stdout or res.stderr).strip().splitlines()[0]
            return True, out
        return False, f"Returned exit code {res.returncode}"
    except (OSError, subprocess.TimeoutExpired) as exc:
        return False, str(exc)


def _check_python_pkg(pkg_name: str) -> tuple[bool, str]:
    try:
        mod = importlib.import_module(pkg_name)
        ver = getattr(mod, "__version__", "Installed")
        return True, str(ver)
    except ImportError:
        return False, "Not Installed"


def run_diagnostics(full: bool = False) -> str:
    """Run comprehensive STW DOCTOR diagnostics inspection."""
    lines = [
        "==================================================================",
        f"                  STW DOCTOR DIAGNOSTICS v{__version__}",
        "            Presented by Santosh TechWorks | Santosh Choubey",
        "==================================================================",
        "",
        "--- Core Environment ---",
        f"  [✓] STW Lang Version: {__version__}",
        f"  [✓] Python Version:   {sys.version.split()[0]} ({sys.executable})",
        f"  [✓] OS Platform:      {platform.system()} {platform.release()} ({platform.machine()})",
    ]

    # Check Pip
    pip_ok, pip_info = _check_cmd([sys.executable, "-m", "pip", "--version"])
    lines.append(f"  [{'✓' if pip_ok else '✗'}] Pip Package Manager: {pip_info}")

    # Check Git
    git_ok, git_info = _check_cmd(["git", "--version"])
    lines.append(f"  [{'✓' if git_ok else '✗'}] Git Version Control: {git_info}")

    # Check PATH
    path_entries = os.environ.get("PATH", "").split(os.pathsep)
    py_scripts = str(Path(sys.executable).parent / "Scripts").casefold()
    path_ok = any(py_scripts in p.casefold() for p in path_entries)
    lines.append(f"  [{'✓' if path_ok else '!'}] User PATH Configuration: {'Configured' if path_ok else 'Python Scripts not explicitly on PATH'}")

    lines.append("")
    lines.append("--- SDKs & Development Tools ---")

    # Check Flutter
    flutter_ok, flutter_info = _check_cmd(["flutter", "--version"])
    lines.append(f"  [{'✓' if flutter_ok else '!'}] Flutter SDK: {flutter_info}")

    # Check Dart
    dart_ok, dart_info = _check_cmd(["dart", "--version"])
    lines.append(f"  [{'✓' if dart_ok else '!'}] Dart SDK: {dart_info}")

    # Check Java
    java_ok, java_info = _check_cmd(["java", "-version"])
    lines.append(f"  [{'✓' if java_ok else '!'}] Java / JDK: {java_info}")

    lines.append("")
    lines.append("--- Required STW Dependencies ---")
    req_pkgs = {
        "beautifulsoup4": "bs4",
        "prompt_toolkit": "prompt_toolkit",
        "reportlab": "reportlab",
        "requests": "requests",
        "rich": "rich",
    }
    missing_reqs = []
    for display_name, mod_name in req_pkgs.items():
        ok, ver = _check_python_pkg(mod_name)
        lines.append(f"  [{'✓' if ok else '✗'}] {display_name}: {ver}")
        if not ok:
            missing_reqs.append(display_name)

    lines.append("")
    lines.append("--- Optional Tools & Build Generators ---")
    pyinstaller_ok, pyinstaller_info = _check_python_pkg("PyInstaller")
    lines.append(f"  [{'✓' if pyinstaller_ok else '!'}] PyInstaller (Executable Builder): {pyinstaller_info}")

    iscc_ok = shutil.which("ISCC.exe") or shutil.which("ISCC")
    lines.append(f"  [{'✓' if iscc_ok else '!'}] Inno Setup Compiler (ISCC): {'Installed' if iscc_ok else 'Not Installed'}")

    if full:
        lines.append("")
        lines.append("--- PATH Directory Analysis ---")
        for idx, entry in enumerate(path_entries[:12], 1):
            lines.append(f"  {idx:02d}. {entry}")

    # Recommendations for missing components
    if missing_reqs or not git_ok or not flutter_ok or not java_ok:
        lines.append("")
        lines.append("------------------------------------------------------------------")
        lines.append("                 MISSING DEPENDENCIES & GUIDANCE")
        lines.append("------------------------------------------------------------------")

        if missing_reqs:
            lines.extend([
                "",
                "[!] Missing STW Core Python Libraries:",
                f"    Needed for: Core STW runtime, REPL, and PDF/web research.",
                f"    Source:     https://pypi.org/",
                f"    Install:    python -m pip install " + " ".join(missing_reqs),
                f"    Verify:     stw doctor",
            ])

        if not git_ok:
            lines.extend([
                "",
                "[!] Git Version Control is missing:",
                "    Needed for: Managing STW script repositories and version control.",
                "    Source:     https://git-scm.com/downloads",
                "    Install:    winget install --id Git.Git",
                "    Verify:     git --version",
            ])

        if not flutter_ok:
            lines.extend([
                "",
                "[!] Flutter SDK is not detected:",
                "    Needed for: Building cross-platform GUI and mobile apps.",
                "    Source:     https://docs.flutter.dev/get-started/install",
                "    Install:    Download Flutter SDK zip or install via flutter official docs.",
                "    Verify:     flutter --version",
            ])

        if not java_ok:
            lines.extend([
                "",
                "[!] Java JDK is not detected:",
                "    Needed for: Android app builds and Java environment tools.",
                "    Source:     https://www.oracle.com/java/technologies/downloads/",
                "    Install:    winget install --id Oracle.JDK.21",
                "    Verify:     java -version",
            ])

    lines.append("")
    lines.append("Status: STW Doctor Inspection Complete.")
    return "\n".join(lines)
