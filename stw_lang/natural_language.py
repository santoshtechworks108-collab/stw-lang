"""Deterministic, allowlisted natural-language intents for existing STW commands."""

from __future__ import annotations

import json
import re
from typing import Any

from stw_lang.ast_nodes import CommandCallNode, ProgramNode
from stw_lang.errors import STWError
from stw_lang.parser import parse_program


def _folder_command(value: str) -> str:
    name = _clean(value)
    if not name or name in (".", "..") or any(char in name for char in ("/", "\\", ":")):
        raise STWError("Natural-language folder creation accepts a folder name only, not a path.")
    return f"CRT FOLDER {json.dumps(name)}"


_INTENTS = (
    (
        re.compile(r"create\s+(?:a\s+)?folder\s+called\s+(.+?)[.!]?$", re.IGNORECASE),
        _folder_command,
    ),
    (
        re.compile(r"find\s+all\s+python\s+files\s+in\s+this\s+directory[.!]?$", re.IGNORECASE),
        lambda _value: 'FIND FILE "*.py" IN "."',
    ),
    (
        re.compile(r"open\s+my\s+([A-Za-z0-9 _.-]+?)[.!]?$", re.IGNORECASE),
        lambda value: f"OPEN APP {json.dumps(_clean(value))}",
    ),
)


def _clean(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
        value = value[1:-1]
    return value.strip()


def translate_intent(request: str) -> str:
    normalized = request.strip()
    for pattern, build in _INTENTS:
        match = pattern.fullmatch(normalized)
        if match:
            candidate = build(match.group(1) if match.lastindex else "")
            _validate_candidate(candidate)
            return candidate
    raise STWError(
        "The deterministic intent adapter does not support this request. "
        "Try creating a folder, finding Python files, or opening an application."
    )


def _validate_candidate(candidate: str) -> None:
    program = parse_program(candidate)
    if len(program.statements) != 1 or not isinstance(program.statements[0], CommandCallNode):
        raise STWError("Natural-language interpretation did not produce one valid STW command.")
    from stw_lang.commands import register_all_commands
    from stw_lang.registry import CommandRegistry

    registry = register_all_commands(CommandRegistry())
    if registry.match(candidate) is None:
        raise STWError("Natural-language interpretation produced an unsupported STW command.")


def execute_intent(request: str, runtime: Any) -> Any:
    candidate = translate_intent(request)
    program = parse_program(candidate)
    interpreter = getattr(runtime, "interpreter", None)
    if interpreter is None:
        raise STWError("The STW interpreter is not available for executing the validated intent.")
    return interpreter.execute_ast(program)
