"""File operations used by the STW command language."""

from __future__ import annotations

from pathlib import Path

from stw_lang.stdlib import filesystem


def create_file(filename: str, content: str = "") -> Path:
    """Create a file and any missing parent directories."""
    return filesystem.crt_file(filename, content)


def write_file(filename: str, content: str, append: bool = False) -> Path:
    """Write or append UTF-8 text, creating the parent directory if needed."""
    return filesystem.write_file(filename, content, append=append)


def read_file(filename: str) -> tuple[Path, str]:
    """Read a UTF-8 text file."""
    return filesystem.read_file(filename)
