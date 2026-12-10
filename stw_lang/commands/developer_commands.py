"""Developer, app launch, and diagnostic commands for STW Lang 2.0."""

from __future__ import annotations

import re
import shlex
import subprocess
import sys
from typing import Any

from stw_lang.errors import STWError
from stw_lang.registry import CommandRegistry
from stw_lang.stdlib import applications

_VALUE = r'(?:"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|.+?)'


def _decode(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {'"', "'"}:
        body = value[1:-1]
        return re.sub(r"\\([\\\"'])", r"\1", body)
    return value


def _get_python_executable(env: Any) -> str:
    try:
        from stw_lang import developer_tools

        for attr in ("resolve_python_executable", "get_active_python", "get_python_executable"):
            fn = getattr(developer_tools, attr, None)
            if callable(fn):
                resolved = fn(env)
                if resolved:
                    return str(resolved)
    except Exception:
        pass
    return sys.executable


def handle_open_app(env: Any, raw_args: str = "", match: Any = None, **kwargs) -> Any:
    from stw_lang.parser import CommandResult

    m = match or re.fullmatch(
        r"OPEN\s+APP\s+(" + _VALUE + r")",
        f"OPEN APP {raw_args}".strip(),
        flags=re.IGNORECASE | re.DOTALL,
        )
    if not m or not m.group(1):
        raise STWError("Syntax error in OPEN APP. Usage: OPEN APP <app_name>")

    app_name = _decode(m.group(1))
    pid = applications.open_app(app_name)
    return CommandResult(f"Launched application '{app_name}' (PID: {pid}).")


def handle_close_app(env: Any, raw_args: str = "", match: Any = None, **kwargs) -> Any:
    from stw_lang.parser import CommandResult

    m = match or re.fullmatch(
        r"CLOSE\s+APP\s+(" + _VALUE + r")",
        f"CLOSE APP {raw_args}".strip(),
        flags=re.IGNORECASE | re.DOTALL,
        )
    if not m or not m.group(1):
        raise STWError("Syntax error in CLOSE APP. Usage: CLOSE APP <app_name>")

    app_name = _decode(m.group(1))
    msg = applications.close_app(app_name, confirm=True)
    return CommandResult(msg)


def handle_doctor(env: Any, raw_args: str = "", match: Any = None, **kwargs) -> Any:
    from stw_lang.doctor.diagnostics import run_diagnostics
    from stw_lang.doctor.fixer import run_doctor_fix
    from stw_lang.parser import CommandResult

    line = f"DOCTOR {raw_args}".strip().upper()
    if "--FIX" in line or "FIX" in line:
        report = run_doctor_fix()
    elif "--FULL" in line or "FULL" in line:
        report = run_diagnostics(full=True)
    else:
        report = run_diagnostics(full=False)

    return CommandResult(report)


def handle_pip(env: Any, raw_args: str = "", match: Any = None, **kwargs) -> Any:
    from stw_lang.parser import CommandResult

    args_str = raw_args.strip()
    if not args_str and match and getattr(match, "lastindex", 0) and match.group(1):
        args_str = match.group(1).strip()

    if not args_str:
        raise STWError("Syntax error in PIP. Usage: pip <subcommand> [args...] (e.g., pip install -e .)")

    py_exe = _get_python_executable(env)
    cmd = [py_exe, "-m", "pip"] + shlex.split(args_str, posix=False)

    completed = subprocess.run(
        cmd,
        cwd=str(env.working_directory),
        capture_output=True,
        text=True,
    )
    output = (completed.stdout or "") + (completed.stderr or "")
    if completed.returncode != 0:
        raise STWError(output.strip() or f"pip exited with code {completed.returncode}")

    return CommandResult(output.strip() or "pip command completed successfully.")


def register_developer_commands(registry: CommandRegistry) -> None:
    registry.register(
        names=["OPEN APP"],
        handler=handle_open_app,
        description="Launch an external application or executable.",
        example='OPEN APP "notepad"',
        category="Application",
        pattern=r"OPEN\s+APP\s+(" + _VALUE + r")",
    )
    registry.register(
        names=["CLOSE APP"],
        handler=handle_close_app,
        description="Terminate an application by process name with confirmation.",
        example='CLOSE APP "notepad"',
        category="Application",
        pattern=r"CLOSE\s+APP\s+(" + _VALUE + r")",
    )
    registry.register(
        names=["DOCTOR", "STW DOCTOR"],
        handler=handle_doctor,
        description="Run STW Lang environment diagnostics and system check.",
        example="STW DOCTOR --FULL",
        category="Developer",
        pattern=r"(?:STW\s+)?DOCTOR(?:\s+--(FULL|FIX)|\s+(FULL|FIX))?",
    )
    registry.register(
        names=["PIP"],
        handler=handle_pip,
        description="Run pip package management commands using the active Python interpreter.",
        example="pip install -e . --no-build-isolation --no-deps",
        category="Developer",
        pattern=r"PIP\s+(.+)",
    )