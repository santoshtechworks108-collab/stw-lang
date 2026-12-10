"""Script executor for STW Lang 2.0."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from stw_lang.errors import STWError
from stw_lang.parser import parse_program
from stw_lang.scripting.loader import load_script


def execute_script_file(script_path: Path, interpreter: Any = None) -> list[tuple[int, Any]]:
    """Execute script commands and blocks in order, returning (line_number, CommandResult) for each statement."""
    from stw_lang.interpreter import Interpreter

    loaded = load_script(script_path)
    interp = interpreter or Interpreter()
    report_directory = script_path.resolve().parent

    script_source = loaded.source if loaded.source is not None else "\n".join(sl.text for sl in loaded.lines)
    if not script_source.strip():
        return []

    try:
        program = parse_program(script_source)
        results = []
        for stmt in program.statements:
            line_num = getattr(stmt, "line", 1)
            res = interp.execute_ast(stmt, report_directory=report_directory)
            results.append((line_num, res))
            if res.should_exit:
                break
        return results
    except STWError as exc:
        if exc.line:
            raise STWError(f"{script_path}:{exc.line}: {exc.raw_message}") from exc
        raise STWError(f"{script_path}: {exc}") from exc
