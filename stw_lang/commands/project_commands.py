"""Project management commands for STW Lang 2.0."""

from __future__ import annotations

import re
from typing import Any

from stw_lang.errors import STWError
from stw_lang.registry import CommandRegistry


def handle_gen_readme(env: Any, raw_args: str = "", **kwargs) -> Any:
    from stw_lang.parser import CommandResult
    from stw_lang.help_system import generate_readme

    path = generate_readme(directory=env.working_directory)
    return CommandResult(f"Generated {path}")


def register_project_commands(registry: CommandRegistry) -> None:
    registry.register(
        names=["GEN README", "GENERATE README"],
        handler=handle_gen_readme,
        description="Generate or update the current directory README.md.",
        example="GEN README",
        category="Project",
        pattern=r"GEN(?:ERATE)?\s+README",
    )
