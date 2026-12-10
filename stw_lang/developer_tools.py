"""Safe discovery and execution primitives for external developer tools."""

from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import shutil
import subprocess
import sys
from typing import Sequence

from stw_lang.errors import STWError


@dataclass(frozen=True)
class ToolResult:
    executable: str
    arguments: tuple[str, ...]
    returncode: int
    stdout: str
    stderr: str

    @property
    def output(self) -> str:
        return "\n".join(part for part in (self.stdout.rstrip(), self.stderr.rstrip()) if part)


class ToolRunner:
    """Runs external programs without a shell and reports failures explicitly."""

    def __init__(self, timeout: float = 30) -> None:
        self.timeout = timeout

    def find(self, tool: str, configured_path: str | None = None) -> str | None:
        candidate = configured_path or os.environ.get(f"STW_{tool.upper()}_EXECUTABLE")
        if candidate:
            path = Path(candidate).expanduser()
            if path.is_file():
                return str(path.resolve())
            discovered = shutil.which(candidate)
            if discovered:
                return discovered
            return None
        return shutil.which(tool)

    def run(
        self,
        executable: str,
        arguments: Sequence[str],
        *,
        cwd: Path | None = None,
        timeout: float | None = None,
        line: int | None = None,
    ) -> ToolResult:
        argv = [str(executable), *(str(arg) for arg in arguments)]
        try:
            completed = subprocess.run(
                argv,
                cwd=str(cwd) if cwd else None,
                shell=False,
                capture_output=True,
                text=True,
                timeout=timeout or self.timeout,
                check=False,
            )
        except FileNotFoundError as exc:
            raise STWError(
                f"Developer tool executable was not found: {executable}",
                code="E301",
                line=line,
            ) from exc
        except subprocess.TimeoutExpired as exc:
            raise STWError(
                f"Command timed out after {timeout or self.timeout:g} seconds: {executable}",
                code="E302",
                line=line,
            ) from exc
        except OSError as exc:
            raise STWError(f"Could not start '{executable}': {exc}", code="E302", line=line) from exc
        return ToolResult(
            executable=str(executable),
            arguments=tuple(str(arg) for arg in arguments),
            returncode=completed.returncode,
            stdout=completed.stdout or "",
            stderr=completed.stderr or "",
        )


def python_candidates(runner: ToolRunner | None = None) -> list[str]:
    runner = runner or ToolRunner()
    candidates: list[str] = []
    for candidate in (
        runner.find("python", sys.executable),
        runner.find("python"),
        runner.find("python3"),
    ):
        if candidate:
            normalized = str(Path(candidate).resolve())
            if normalized not in candidates:
                candidates.append(normalized)
    launcher = runner.find("py")
    if launcher:
        result = runner.run(launcher, ["-0p"])
        if result.returncode == 0:
            for line in result.stdout.splitlines():
                path = line.strip()
                if "*" in path:
                    path = path.rsplit("*", 1)[-1].strip()
                elif path.startswith("-"):
                    path = path.split(maxsplit=1)[-1].strip() if len(path.split()) > 1 else ""
                path = path.strip('"')
                if path and Path(path).is_file():
                    normalized = str(Path(path).resolve())
                    if normalized not in candidates:
                        candidates.append(normalized)
    return candidates


def format_tool_result(result: ToolResult, operation: str) -> str:
    body = result.output
    if result.returncode == 0:
        return body or f"{operation} completed successfully."
    detail = body or "The tool did not provide an error message."
    return f"{operation} failed with exit code {result.returncode}.\n{detail}"
