"""Standard Library - Filesystem module for STW Lang 2.0."""

from __future__ import annotations

import os
from pathlib import Path
import shutil

from stw_lang.errors import STWError


def _target(filename: str, working_dir: Path | None = None) -> Path:
    path = Path(filename).expanduser()
    if not path.is_absolute():
        path = (working_dir or Path.cwd()) / path
    return path


def crt_file(filename: str, content: str = "", working_dir: Path | None = None) -> Path:
    """Create a file and any missing parent directories."""
    path = _target(filename, working_dir)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    except OSError as exc:
        raise STWError(f"Could not create {path}: {exc}") from exc
    return path


def write_file(filename: str, content: str, append: bool = False, working_dir: Path | None = None) -> Path:
    """Write or append UTF-8 text, creating parent directory if needed."""
    path = _target(filename, working_dir)
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with path.open("a" if append else "w", encoding="utf-8", newline="") as stream:
            stream.write(content)
    except OSError as exc:
        action = "append to" if append else "write"
        raise STWError(f"Could not {action} {path}: {exc}") from exc
    return path


def read_file(filename: str, working_dir: Path | None = None) -> tuple[Path, str]:
    """Read a UTF-8 text file."""
    path = _target(filename, working_dir)
    try:
        return path, path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise STWError(f"Could not read {path}: {exc}") from exc


def delete_file(filename: str, working_dir: Path | None = None) -> Path:
    """Delete a file or empty directory."""
    path = _target(filename, working_dir)
    try:
        if path.is_dir():
            shutil.rmtree(path)
        elif path.is_file():
            path.unlink()
        else:
            raise STWError(f"Path does not exist: {path}")
    except OSError as exc:
        raise STWError(f"Could not delete {path}: {exc}") from exc
    return path


def list_dir(filename: str = ".", working_dir: Path | None = None) -> list[str]:
    """List entries in directory."""
    path = _target(filename, working_dir)
    try:
        return [entry.name for entry in path.iterdir()]
    except OSError as exc:
        raise STWError(f"Could not list directory {path}: {exc}") from exc


def file_exists(filename: str, working_dir: Path | None = None) -> bool:
    """Check if file or directory exists."""
    return _target(filename, working_dir).exists()
