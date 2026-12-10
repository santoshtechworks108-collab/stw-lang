"""UI and formatting commands for STW Lang 2.0."""

from __future__ import annotations

import re
from typing import Any

from stw_lang.registry import CommandRegistry


def handle_show_banner(env: Any, raw_args: str = "", **kwargs) -> Any:
    from stw_lang.parser import CommandResult

    return CommandResult("STW Lang 2.0 — Presented by Santosh TechWorks")


def register_ui_commands(registry: CommandRegistry) -> None:
    registry.register(
        names=["SHOW BANNER"],
        handler=handle_show_banner,
        description="Display STW Lang banner information.",
        example="SHOW BANNER",
        category="UI",
        pattern=r"SHOW\s+BANNER",
    )
