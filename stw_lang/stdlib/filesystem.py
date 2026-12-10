"""Standard Library - Filesystem module for STW Lang 2.0."""

from __future__ import annotations

import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time
from typing import Any

from stw_lang.errors import STWError


def get_system_protected_dirs() -> set[Path]:
    """Return OS system directories whose contents/children are protected."""
    protected: set[Path] = set()
    if sys.platform == "win32":
        sys_root = os.environ.get("SystemRoot", "C:\\Windows")
        try:
            protected.add(Path(sys_root).resolve())
        except Exception:
            pass

        pf = os.environ.get("ProgramFiles", "C:\\Program Files")
        try:
            protected.add(Path(pf).resolve())
        except Exception:
            pass

        pf86 = os.environ.get("ProgramFiles(x86)", "C:\\Program Files (x86)")
        if pf86:
            try:
                protected.add(Path(pf86).resolve())
            except Exception:
                pass
    else:
        posix_dirs = (
            "/etc", "/usr", "/var", "/bin", "/sbin", "/lib", "/lib64",
            "/sys", "/proc", "/boot", "/dev", "/System", "/Library", "/Applications"
        )
        for sys_dir in posix_dirs:
            try:
                p = Path(sys_dir)
                if p.exists():
                    protected.add(p.resolve())
            except Exception:
                pass
    return protected


def get_protected_roots() -> set[Path]:
    """Return protected root paths (drives, system roots, home directory)."""
    roots: set[Path] = set()
    try:
        roots.add(Path("/").resolve())
    except Exception:
        pass

    if sys.platform == "win32":
        for drive in ("C", "D", "E", "F"):
            try:
                d_path = Path(f"{drive}:\\")
                if d_path.exists():
                    roots.add(d_path.resolve())
            except Exception:
                pass

        user_prof = os.environ.get("USERPROFILE")
        if user_prof:
            try:
                roots.add(Path(user_prof).resolve())
            except Exception:
                pass

    try:
        roots.add(Path.home().resolve())
    except Exception:
        pass

    return roots


def get_protected_paths() -> set[Path]:
    """Return platform-aware set of all protected system paths."""
    return get_system_protected_dirs() | get_protected_roots()


# Backwards compatibility alias
PROTECTED_PATHS = get_protected_paths()


def _target(filename: str, working_dir: Path | None = None) -> Path:
    path = Path(filename).expanduser()
    if not path.is_absolute():
        path = (working_dir or Path.cwd()) / path
    try:
        return path.resolve(strict=False)
    except Exception:
        return path.absolute()


def is_protected_target(path: Path) -> bool:
    """Check if target path itself or its location inside OS system directories violates security rules."""
    try:
        resolved = path.resolve(strict=False)
    except Exception:
        resolved = path.absolute()

    # 1. Exact match with any protected root or system directory
    for prot in get_protected_paths():
        try:
            if resolved == prot:
                return True
        except Exception:
            pass

    # 2. Inside any OS system protected directory
    for sys_dir in get_system_protected_dirs():
        try:
            if sys_dir in resolved.parents:
                return True
        except Exception:
            pass

    return False


def is_critical_path(path: Path) -> bool:
    """Check if path is a protected system directory or ancestor of one."""
    try:
        resolved = path.resolve(strict=False)
    except Exception:
        resolved = path.absolute()

    if is_protected_target(resolved):
        return True

    # Bi-directional check: check if resolved is an ancestor of any protected root or system dir
    for prot in get_protected_paths():
        try:
            if resolved in prot.parents:
                return True
        except Exception:
            pass

    return False


def crt_file(filename: str, content: str = "", working_dir: Path | None = None) -> Path:
    """Create a file and any missing parent directories."""
    path = _target(filename, working_dir)
    if is_protected_target(path):
        raise STWError(f"Protected system path cannot be created or modified: {path}")
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
    except OSError as exc:
        raise STWError(f"Could not create {path}: {exc}") from exc
    return path


def crt_folder(folder_name: str, working_dir: Path | None = None) -> Path:
    """Create a directory and any missing parent directories."""
    path = _target(folder_name, working_dir)
    if is_protected_target(path):
        raise STWError(f"Protected system path cannot be created: {path}")
    try:
        path.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        raise STWError(f"Could not create folder {path}: {exc}") from exc
    return path


def write_file(filename: str, content: str, append: bool = False, working_dir: Path | None = None) -> Path:
    """Write or append UTF-8 text, creating parent directory if needed."""
    path = _target(filename, working_dir)
    if is_protected_target(path):
        raise STWError(f"Protected system path cannot be modified: {path}")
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


def delete_file(
    filename: str,
    working_dir: Path | None = None,
    confirm: bool = False,
    io_handler: Any = None,
) -> Path:
    """Delete a file or empty directory with security checks and optional confirmation."""
    path = _target(filename, working_dir)
    if is_critical_path(path):
        raise STWError(f"Protected system path cannot be deleted: {path}")

    if confirm and io_handler and hasattr(io_handler, "input"):
        answer = io_handler.input(f"Are you sure you want to permanently DELETE '{path}'? [Y/N]: ")
        if answer.strip().lower() not in ("y", "yes"):
            raise STWError(f"DELETE cancelled for '{path}'.")

    try:
        if path.is_dir():
            shutil.rmtree(path)
        elif path.is_file() or path.is_symlink():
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


def find_file(pattern: str, search_dir: str = ".", working_dir: Path | None = None) -> list[Path]:
    """Search for matching files in directory tree."""
    path = _target(search_dir, working_dir)
    if not path.is_dir():
        raise STWError(f"Directory does not exist: {path}")
    results = []
    try:
        glob_pattern = f"*{pattern}*" if not ("*" in pattern or "?" in pattern) else pattern
        for match in path.rglob(glob_pattern):
            results.append(match)
    except OSError as exc:
        raise STWError(f"Error searching in {path}: {exc}") from exc
    return results


def copy_file(source: str, destination: str, working_dir: Path | None = None) -> Path:
    """Copy file or directory to destination."""
    src = _target(source, working_dir)
    dst = _target(destination, working_dir)
    if not src.exists():
        raise STWError(f"Source path does not exist: {src}")
    if is_protected_target(dst):
        raise STWError(f"Destination is a protected system path and cannot be overwritten: {dst}")

    try:
        if src.is_dir():
            if dst.exists():
                dst = dst / src.name
            if is_protected_target(dst):
                raise STWError(f"Destination is a protected system path: {dst}")
            shutil.copytree(src, dst, dirs_exist_ok=True)
        else:
            if dst.is_dir():
                dst = dst / src.name
            if is_protected_target(dst):
                raise STWError(f"Destination is a protected system path: {dst}")
            dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(src, dst)
    except OSError as exc:
        raise STWError(f"Could not copy {src} to {dst}: {exc}") from exc
    return dst


def move_file(source: str, destination: str, working_dir: Path | None = None) -> Path:
    """Move file or directory to destination."""
    src = _target(source, working_dir)
    dst = _target(destination, working_dir)
    if is_critical_path(src):
        raise STWError(f"Protected system path cannot be moved: {src}")
    if is_protected_target(dst):
        raise STWError(f"Destination is a protected system path: {dst}")
    if not src.exists():
        raise STWError(f"Source path does not exist: {src}")
    try:
        if dst.is_dir():
            dst = dst / src.name
        if is_protected_target(dst):
            raise STWError(f"Destination is a protected system path: {dst}")
        dst.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(src), str(dst))
    except OSError as exc:
        raise STWError(f"Could not move {src} to {dst}: {exc}") from exc
    return dst


def rename_file(source: str, new_name: str, working_dir: Path | None = None) -> Path:
    """Rename a file or folder in place."""
    src = _target(source, working_dir)
    if is_critical_path(src):
        raise STWError(f"Protected system path cannot be renamed: {src}")
    if not src.exists():
        raise STWError(f"Source path does not exist: {src}")

    dst = src.parent / new_name
    if is_protected_target(dst):
        raise STWError(f"Rename target is a protected system path: {dst}")
    try:
        src.rename(dst)
    except OSError as exc:
        raise STWError(f"Could not rename {src} to {new_name}: {exc}") from exc
    return dst


def open_file(filename: str, working_dir: Path | None = None) -> Path:
    """Open a file using the system default application without a shell."""
    path = _target(filename, working_dir)
    if not path.exists():
        raise STWError(f"File does not exist: {path}")

    try:
        if sys.platform == "win32":
            os.startfile(str(path))
        elif sys.platform == "darwin":
            subprocess.run(["open", str(path)], shell=False, check=True)
        else:
            subprocess.run(["xdg-open", str(path)], shell=False, check=True)
    except Exception as exc:
        raise STWError(f"Could not open file {path}: {exc}") from exc
    return path


def get_trash_dir() -> Path:
    """Return path to STW recoverable trash directory."""
    trash = Path.home() / ".stw" / "trash"
    trash.mkdir(parents=True, exist_ok=True)
    return trash


def burn_file(
    pattern_or_path: str,
    working_dir: Path | None = None,
    confirm: bool = True,
    io_handler: Any = None,
) -> str:
    """Move matching files to recoverable STW trash with confirmation."""
    search_path = _target(pattern_or_path, working_dir)

    matches: list[Path] = []
    if search_path.exists():
        matches = [search_path]
    else:
        matches = find_file(pattern_or_path, search_dir=".", working_dir=working_dir)

    if not matches:
        raise STWError(f"No files matching '{pattern_or_path}' were found to BURN.")

    # Filter out protected system paths
    valid_matches = [m for m in matches if not is_critical_path(m)]
    if not valid_matches:
        raise STWError("Selected path(s) are protected system directories and cannot be burned.")

    selected_file = valid_matches[0]
    if len(valid_matches) > 1 and io_handler and hasattr(io_handler, "input"):
        options_str = "\n".join(f"{i+1}. {m}" for i, m in enumerate(valid_matches[:10]))
        choice = io_handler.input(f"Multiple matches found:\n{options_str}\nSelect item number to BURN: ")
        try:
            idx = int(choice.strip()) - 1
            if 0 <= idx < len(valid_matches):
                selected_file = valid_matches[idx]
        except ValueError:
            pass

    if confirm and io_handler and hasattr(io_handler, "input"):
        answer = io_handler.input(f"Are you sure you want to BURN '{selected_file}' to STW Trash? [Y/N]: ")
        if answer.strip().lower() not in ("y", "yes"):
            return f"BURN cancelled for '{selected_file}'."

    trash_dir = get_trash_dir()
    timestamp = int(time.time())
    trash_item_name = f"{timestamp}_{selected_file.name}"
    trash_path = trash_dir / trash_item_name

    if is_protected_target(trash_path):
        raise STWError(f"Trash destination is protected: {trash_path}")

    metadata = {
        "original_path": str(selected_file.resolve()),
        "trash_path": str(trash_path),
        "burned_at": timestamp,
    }
    meta_path = trash_dir / f"{trash_item_name}.json"

    try:
        meta_path.write_text(json.dumps(metadata, indent=2), encoding="utf-8")
        shutil.move(str(selected_file), str(trash_path))
    except OSError as exc:
        raise STWError(f"Could not BURN '{selected_file}': {exc}") from exc

    return f"BURNED '{selected_file}' -> Moved to STW Recoverable Trash ({trash_item_name})."


def restore_file(item_id: str) -> str:
    """Restore a burned item from STW Trash."""
    trash_dir = get_trash_dir()
    matching_meta = list(trash_dir.glob(f"*{item_id}*.json"))
    if not matching_meta:
        raise STWError(f"No trash record found matching '{item_id}'.")

    meta_file = matching_meta[0]
    try:
        metadata = json.loads(meta_file.read_text(encoding="utf-8"))
        orig_path = Path(metadata["original_path"])
        trash_path = Path(metadata["trash_path"])

        if is_protected_target(orig_path):
            raise STWError(f"Cannot restore item to protected location: {orig_path}")

        if not trash_path.exists():
            raise STWError(f"Trash backup for '{item_id}' is missing.")

        orig_path.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(trash_path), str(orig_path))
        meta_file.unlink(missing_ok=True)
        return f"Restored '{orig_path.name}' to {orig_path}."
    except Exception as exc:
        raise STWError(f"Could not restore item '{item_id}': {exc}") from exc


def file_exists(filename: str, working_dir: Path | None = None) -> bool:
    """Check if file or directory exists."""
    return _target(filename, working_dir).exists()
