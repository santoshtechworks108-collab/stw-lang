"""Build a one-file STW executable and optionally package it with Inno Setup."""

from __future__ import annotations

import argparse
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
LOGO = ROOT / "stw_lang" / "assets" / "Santosh_TechWorks_Developer_Icon_512.png"
ICON = ROOT / "stw_lang" / "assets" / "stw.ico"


def build(include_setup: bool = False) -> Path:
    if not LOGO.is_file():
        raise SystemExit(f"Brand asset not found: {LOGO}")
    command = [
        sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean",
        "--onefile", "--name", "stw", "--console", "--specpath", str(ROOT / "build"),
        "--add-data", f"{LOGO}{';' if sys.platform == 'win32' else ':'}stw_lang/assets",
    ]
    if ICON.is_file():
        command.extend(["--icon", str(ICON)])
    command.append(str(ROOT / "stw.py"))
    subprocess.run(command, cwd=ROOT, check=True)
    executable = ROOT / "dist" / ("stw.exe" if sys.platform == "win32" else "stw")
    if include_setup:
        if sys.platform != "win32":
            raise SystemExit("Inno Setup packaging is available only on Windows.")
        compiler = shutil.which("ISCC.exe") or shutil.which("ISCC")
        if not compiler:
            raise SystemExit("Inno Setup is not installed or ISCC.exe is not on PATH.")
        subprocess.run(
            [compiler, f"/DAppExe={executable}", str(ROOT / "scripts" / "stw_installer.iss")],
            cwd=ROOT,
            check=True,
        )
    return executable


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inno", action="store_true", help="build a Windows setup installer with Inno Setup")
    args = parser.parse_args()
    result = build(args.inno)
    print(f"Built {result}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
