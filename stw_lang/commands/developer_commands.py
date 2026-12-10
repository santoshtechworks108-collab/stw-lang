"""Developer, app launch, and diagnostic commands for STW Lang 2.0."""

from __future__ import annotations

import re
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


def handle_open_app(env: Any, raw_args: str = "", match: Any = None, **kwargs) -> Any:
    from stw_lang.parser import CommandResult

    m = match or re.fullmatch(r"OPEN\s+APP\s+(" + _VALUE + r")", f"OPEN APP {raw_args}".strip(), flags=re.IGNORECASE | re.DOTALL)
    if not m or not m.group(1):
        raise STWError('Syntax error in OPEN APP. Usage: OPEN APP <app_name>')

    app_name = _decode(m.group(1))
    pid = applications.open_app(app_name)
    return CommandResult(f"Launched application '{app_name}' (PID: {pid}).")


def handle_close_app(env: Any, raw_args: str = "", match: Any = None, **kwargs) -> Any:
    from stw_lang.parser import CommandResult

    m = match or re.fullmatch(r"CLOSE\s+APP\s+(" + _VALUE + r")", f"CLOSE APP {raw_args}".strip(), flags=re.IGNORECASE | re.DOTALL)
    if not m or not m.group(1):
        raise STWError('Syntax error in CLOSE APP. Usage: CLOSE APP <app_name>')

    app_name = _decode(m.group(1))
    msg = applications.close_app(app_name, confirm=True)
    return CommandResult(msg)


def handle_doctor(env: Any, raw_args: str = "", match: Any = None, **kwargs) -> Any:
    from stw_lang.parser import CommandResult
    from stw_lang.doctor.diagnostics import run_diagnostics
    from stw_lang.doctor.fixer import run_doctor_fix

    line = f"DOCTOR {raw_args}".strip().upper()
    if "--FIX" in line or "FIX" in line:
        report = run_doctor_fix()
    elif "--FULL" in line or "FULL" in line:
        report = run_diagnostics(full=True)
    else:
        report = run_diagnostics(full=False)

    return CommandResult(report)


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
