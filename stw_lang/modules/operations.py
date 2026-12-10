"""stwOperations module for STW Lang 2.0 (File & Filesystem Operations)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from stw_lang.modules.base import STWModule
from stw_lang.stdlib import filesystem


class STWOperations(STWModule):
    """File and filesystem management module for STW Lang 2.0."""

    name: str = "stwOperations"
    description: str = "File and filesystem operations module"

    def crt_file(self, filename: str, content: str = "", working_dir: Path | None = None) -> Path:
        """Create a file and any missing parent directories."""
        return filesystem.crt_file(filename, content=content, working_dir=working_dir)

    def crt_folder(self, folder_name: str, working_dir: Path | None = None) -> Path:
        """Create a folder and any missing parent directories."""
        return filesystem.crt_folder(folder_name, working_dir=working_dir)

    def write_file(self, filename: str, content: str, append: bool = False, working_dir: Path | None = None) -> Path:
        """Write or append text content to a file."""
        return filesystem.write_file(filename, content=content, append=append, working_dir=working_dir)

    def read_file(self, filename: str, working_dir: Path | None = None) -> tuple[Path, str]:
        """Read text content from a file."""
        return filesystem.read_file(filename, working_dir=working_dir)

    def delete_file(self, filename: str, working_dir: Path | None = None, confirm: bool = False) -> Path:
        """Delete a file or folder."""
        return filesystem.delete_file(filename, working_dir=working_dir, confirm=confirm)

    def list_dir(self, directory: str = ".", working_dir: Path | None = None) -> list[str]:
        """List contents of a directory."""
        return filesystem.list_dir(directory, working_dir=working_dir)

    def find_file(self, pattern: str, search_dir: str = ".", working_dir: Path | None = None) -> list[Path]:
        """Find files matching pattern in a directory."""
        return filesystem.find_file(pattern, search_dir=search_dir, working_dir=working_dir)

    def copy_file(self, source: str, destination: str, working_dir: Path | None = None) -> Path:
        """Copy a file or directory."""
        return filesystem.copy_file(source, destination, working_dir=working_dir)

    def move_file(self, source: str, destination: str, working_dir: Path | None = None) -> Path:
        """Move a file or directory."""
        return filesystem.move_file(source, destination, working_dir=working_dir)

    def rename_file(self, source: str, new_name: str, working_dir: Path | None = None) -> Path:
        """Rename a file or directory."""
        return filesystem.rename_file(source, new_name, working_dir=working_dir)

    def open_file(self, filename: str, working_dir: Path | None = None) -> Path:
        """Open a file with system default viewer."""
        return filesystem.open_file(filename, working_dir=working_dir)

    def burn(self, pattern_or_path: str, working_dir: Path | None = None, confirm: bool = True) -> str:
        """Move item to STW recoverable trash."""
        return filesystem.burn_file(pattern_or_path, working_dir=working_dir, confirm=confirm)

    def restore(self, item_id: str) -> str:
        """Restore item from STW trash."""
        return filesystem.restore_file(item_id)
