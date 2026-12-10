"""System and control commands for STW Lang 2.0."""

from __future__ import annotations

import re
from typing import Any

from stw_lang.errors import STWError
from stw_lang.registry import CommandRegistry
from stw_lang.stdlib import system

_VALUE = r'(?:"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|.+?)'


def _decode(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {'"', "'"}:
        body = value[1:-1]
        return re.sub(r"\\([\\\"'])", r"\1", body)
    return value


def handle_help(env: Any, raw_args: str = "", match: Any = None, **kwargs) -> Any:
    from stw_lang.parser import CommandResult
    from stw_lang.help_system import help_text

    topic = raw_args.strip() if raw_args else None
    if match and match.group(1):
        topic = match.group(1).strip()
    return CommandResult(help_text(topic))


def handle_clear(env: Any, raw_args: str = "", **kwargs) -> Any:
    from stw_lang.parser import CommandResult

    return CommandResult(clear_screen=True)


def handle_exit(env: Any, raw_args: str = "", **kwargs) -> Any:
    from stw_lang.parser import CommandResult

    return CommandResult(should_exit=True)


def handle_sys_info(env: Any, raw_args: str = "", **kwargs) -> Any:
    from stw_lang.parser import CommandResult

    info = system.system_info()
    lines = [f"System Diagnostics:"] + [f"  {k}: {v}" for k, v in info.items()]
    return CommandResult("\n".join(lines))


def handle_sys_os(env: Any, raw_args: str = "", **kwargs) -> Any:
    from stw_lang.parser import CommandResult

    return CommandResult(system.sys_os())


def handle_sys_memory(env: Any, raw_args: str = "", **kwargs) -> Any:
    from stw_lang.parser import CommandResult

    return CommandResult(system.sys_memory())


def handle_sys_disk(env: Any, raw_args: str = "", **kwargs) -> Any:
    from stw_lang.parser import CommandResult

    drive = _decode(raw_args) if raw_args.strip() else "."
    return CommandResult(system.sys_disk(drive))


def handle_sys_process(env: Any, raw_args: str = "", **kwargs) -> Any:
    from stw_lang.parser import CommandResult

    return CommandResult(system.sys_process())


def handle_sys_env(env: Any, raw_args: str = "", **kwargs) -> Any:
    from stw_lang.parser import CommandResult

    envs = system.sys_env()
    top_envs = list(envs.items())[:20]
    lines = ["Environment Variables (Top 20):"] + [f"  {k}={v}" for k, v in top_envs]
    return CommandResult("\n".join(lines))


def handle_wait(env: Any, raw_args: str = "", match: Any = None, **kwargs) -> Any:
    from stw_lang.parser import CommandResult

    m = match
    if not m or not m.group(1):
        line = f"WAIT {raw_args}".strip()
        m = re.fullmatch(r"WAIT\s+([0-9.]+)(?:\s+(SECONDS|MINUTES))?", line, flags=re.IGNORECASE)

    if not m or not m.group(1):
        raise STWError("Syntax error in WAIT. Usage: WAIT <number> [SECONDS|MINUTES]")

    try:
        amount = float(m.group(1))
    except (ValueError, IndexError, TypeError):
        raise STWError("Syntax error in WAIT. Usage: WAIT <number> [SECONDS|MINUTES]")

    unit = "SECONDS"
    if m.lastindex and m.lastindex >= 2 and m.group(2):
        unit = m.group(2).upper()

    sec = amount * 60.0 if unit == "MINUTES" else amount

    system.wait_seconds(sec)
    return CommandResult(f"Waited {amount} {unit.lower()}.")


def handle_open_url(env: Any, raw_args: str = "", match: Any = None, **kwargs) -> Any:
    from stw_lang.parser import CommandResult

    url = _decode(raw_args)
    if not url:
        raise STWError("Syntax error in OPEN URL. Usage: OPEN URL <url>")

    system.open_url(url)
    return CommandResult(f"Opened URL: {url}")


def handle_use(env: Any, raw_args: str = "", match: Any = None, **kwargs) -> Any:
    from stw_lang.parser import CommandResult
    from stw_lang.runtime import Runtime

    mod_name = raw_args.strip()
    if match and match.group(1):
        mod_name = match.group(1).strip()
    if not mod_name:
        raise STWError("Syntax error in USE. Usage: Use <ModuleName>")

    runtime = getattr(env, "runtime", None) or Runtime.get_instance()
    module = runtime.load_module(mod_name)
    return CommandResult(f"Loaded module {module.name} successfully.")


def register_system_commands(registry: CommandRegistry) -> None:
    registry.register(
        names=["USE"],
        handler=handle_use,
        description="Load an STW Lang 2.0 module into current execution scope.",
        example="Use stwOperations",
        category="System",
        pattern=r"USE\s+([A-Za-z_]\w*)",
    )
    registry.register(
        names=["HELP"],
        handler=handle_help,
        description="Show command help.",
        example="HELP [command]",
        category="System",
        pattern=r"HELP(?:\s+(.+))?",
    )
    registry.register(
        names=["CLEAR"],
        handler=handle_clear,
        description="Clear the terminal screen.",
        example="CLEAR",
        category="System",
        pattern=r"CLEAR",
    )
    registry.register(
        names=["EXIT", "QUIT", "BYE"],
        handler=handle_exit,
        description="Leave the interactive shell.",
        example="EXIT",
        category="System",
        pattern=r"(?:EXIT|QUIT|BYE)",
    )
    registry.register(
        names=["SYS INFO"],
        handler=handle_sys_info,
        description="Display general OS & system diagnostic summary.",
        example="SYS INFO",
        category="System",
        pattern=r"SYS\s+INFO",
    )
    registry.register(
        names=["SYS OS"],
        handler=handle_sys_os,
        description="Display operating system platform details.",
        example="SYS OS",
        category="System",
        pattern=r"SYS\s+OS",
    )
    registry.register(
        names=["SYS MEMORY"],
        handler=handle_sys_memory,
        description="Display system RAM usage diagnostics.",
        example="SYS MEMORY",
        category="System",
        pattern=r"SYS\s+MEMORY",
    )
    registry.register(
        names=["SYS DISK"],
        handler=handle_sys_disk,
        description="Display disk drive storage diagnostics.",
        example="SYS DISK",
        category="System",
        pattern=r"SYS\s+DISK",
    )
    registry.register(
        names=["SYS PROCESS"],
        handler=handle_sys_process,
        description="Display top running system processes.",
        example="SYS PROCESS",
        category="System",
        pattern=r"SYS\s+PROCESS",
    )
    registry.register(
        names=["SYS ENV"],
        handler=handle_sys_env,
        description="Display active environment variables.",
        example="SYS ENV",
        category="System",
        pattern=r"SYS\s+ENV",
    )
    registry.register(
        names=["WAIT"],
        handler=handle_wait,
        description="Pause execution for specified duration.",
        example="WAIT 5 SECONDS",
        category="System",
        pattern=r"WAIT\s+([0-9.]+)(?:\s+(SECONDS|MINUTES))?",
    )
    registry.register(
        names=["OPEN URL"],
        handler=handle_open_url,
        description="Launch URL in default web browser.",
        example='OPEN URL "https://example.com"',
        category="System",
        pattern=r"OPEN\s+URL\s+(" + _VALUE + r")",
    )
