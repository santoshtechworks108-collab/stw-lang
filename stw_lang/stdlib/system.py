"""Standard Library - System management module for STW Lang 2.0."""

from __future__ import annotations

import os
import platform
import shlex
import subprocess
import sys
import time
import webbrowser

from stw_lang.errors import STWError


def system_info() -> dict[str, str]:
    """Retrieve general system summary."""
    return {
        "os": platform.system(),
        "release": platform.release(),
        "version": platform.version(),
        "machine": platform.machine(),
        "processor": platform.processor(),
        "python_version": sys.version.split()[0],
    }


def sys_os() -> str:
    """Return formatted OS platform summary."""
    return f"{platform.system()} {platform.release()} ({platform.machine()}) - Build {platform.version()}"


def sys_memory() -> str:
    """Return memory information."""
    try:
        if sys.platform == "win32":
            import ctypes
            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [
                    ("dwLength", ctypes.c_ulong),
                    ("dwMemoryLoad", ctypes.c_ulong),
                    ("ullTotalPhys", ctypes.c_ulonglong),
                    ("ullAvailPhys", ctypes.c_ulonglong),
                    ("ullTotalPageFile", ctypes.c_ulonglong),
                    ("ullAvailPageFile", ctypes.c_ulonglong),
                    ("ullTotalVirtual", ctypes.c_ulonglong),
                    ("ullAvailVirtual", ctypes.c_ulonglong),
                    ("sullAvailExtendedVirtual", ctypes.c_ulonglong),
                ]
            stat = MEMORYSTATUSEX()
            stat.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(stat))
            total_gb = stat.ullTotalPhys / (1024 ** 3)
            avail_gb = stat.ullAvailPhys / (1024 ** 3)
            used_pct = stat.dwMemoryLoad
            return f"RAM Load: {used_pct}% | Available: {avail_gb:.2f} GB / Total: {total_gb:.2f} GB"
        else:
            return f"Memory diagnostics active on {platform.system()}"
    except Exception as exc:
        return f"Memory info unavailable: {exc}"


def sys_disk(drive_path: str = ".") -> str:
    """Return disk drive space info."""
    try:
        usage = shutil_disk_usage(drive_path)
        total_gb = usage.total / (1024 ** 3)
        free_gb = usage.free / (1024 ** 3)
        used_gb = usage.used / (1024 ** 3)
        used_pct = (usage.used / usage.total) * 100
        return f"Disk Space: {used_pct:.1f}% Used | Free: {free_gb:.2f} GB | Used: {used_gb:.2f} GB | Total: {total_gb:.2f} GB"
    except Exception as exc:
        return f"Disk info unavailable: {exc}"


def shutil_disk_usage(path: str):
    import shutil
    return shutil.disk_usage(path)


def sys_process() -> str:
    """List running processes (top 15)."""
    try:
        if sys.platform == "win32":
            out = subprocess.check_output(["tasklist", "/NH", "/FI", "STATUS eq running"], text=True)
            lines = [line.strip() for line in out.splitlines() if line.strip()]
            top = lines[:15]
            return "Running System Processes (Top 15):\n" + "\n".join(top)
        else:
            out = subprocess.check_output(["ps", "aux"], text=True)
            lines = [line.strip() for line in out.splitlines() if line.strip()]
            top = lines[:15]
            return "Running System Processes (Top 15):\n" + "\n".join(top)
    except Exception as exc:
        return f"Process list unavailable: {exc}"


def sys_env() -> dict[str, str]:
    """Retrieve environment variables."""
    return dict(os.environ)


def get_env(key: str, default: str = "") -> str:
    """Read system environment variable."""
    return os.environ.get(key, default)


def set_env(key: str, value: str) -> None:
    """Set system environment variable for current process."""
    os.environ[key] = value


def wait_seconds(seconds: float) -> None:
    """Pause execution for specified duration in seconds."""
    time.sleep(seconds)


def open_url(url: str) -> bool:
    """Open URL in system default web browser."""
    if not (url.startswith("http://") or url.startswith("https://")):
        url = "https://" + url
    return webbrowser.open(url)


def run_command(command: str | list[str], timeout: float = 30.0) -> tuple[int, str, str]:
    """Execute a system command safely without a shell."""
    try:
        if isinstance(command, str):
            posix_mode = (sys.platform != "win32")
            cmd_args = shlex.split(command, posix=posix_mode)
        else:
            cmd_args = list(command)

        if not cmd_args:
            raise STWError("Empty command provided.")

        completed = subprocess.run(
            cmd_args,
            shell=False,
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
        )
        return completed.returncode, completed.stdout or "", completed.stderr or ""
    except subprocess.TimeoutExpired as exc:
        raise STWError(f"Command timed out after {timeout} seconds.") from exc
    except OSError as exc:
        raise STWError(f"Failed to execute command: {exc}") from exc
