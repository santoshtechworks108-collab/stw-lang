"""Script loader for reading and preparing .stw scripts."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from stw_lang.errors import STWError


@dataclass
class ScriptLine:
    line_number: int
    text: str


@dataclass
class LoadedScript:
    path: Path
    lines: list[ScriptLine]
    source: str | None = None


def load_script(path: Path) -> LoadedScript:
    path = path.expanduser()
    try:
        content = path.read_text(encoding="utf-8")
    except (OSError, UnicodeError) as exc:
        raise STWError(f"Could not read script {path}: {exc}") from exc

    script_lines: list[ScriptLine] = []
    for index, line in enumerate(content.splitlines(), 1):
        stripped = line.strip()
        if stripped and not stripped.startswith("#"):
            script_lines.append(ScriptLine(line_number=index, text=line))

    return LoadedScript(path=path, lines=script_lines, source=content)
