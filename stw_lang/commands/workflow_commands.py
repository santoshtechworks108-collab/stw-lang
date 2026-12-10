"""Python, Git, and Flutter developer workflow commands."""

from __future__ import annotations

import os
from pathlib import Path
import re
import sys
from typing import Any

from stw_lang.developer_tools import ToolRunner, format_tool_result, python_candidates
from stw_lang.errors import STWError
from stw_lang.registry import CommandRegistry
from stw_lang.runtime import Runtime


_RUNNER = ToolRunner(timeout=30)
_QUOTED_TOKEN = re.compile(r'"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|\S+')
_PACKAGE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]*(?:\[[A-Za-z0-9_,.-]+\])?")
_PROJECT = re.compile(r"[A-Za-z][A-Za-z0-9_]*")


def _tokens(text: str) -> list[str]:
    values = []
    offset = 0
    for found in _QUOTED_TOKEN.finditer(text):
        if text[offset:found.start()].strip():
            raise STWError("Could not parse command arguments. Quote values containing spaces.")
        token = found.group(0)
        if token[:1] in ('"', "'") and token[-1:] == token[:1]:
            token = token[1:-1]
            token = re.sub(r"\\([\\\"'])", r"\1", token)
        elif token.startswith(('"', "'")):
            raise STWError("Unterminated quoted command argument.")
        values.append(token)
        offset = found.end()
    if text[offset:].strip():
        raise STWError("Could not parse command arguments. Quote values containing spaces.")
    return values


def _runtime(env: Any = None) -> Runtime:
    return getattr(env, "runtime", None) or Runtime.get_instance()


def _result(text: str):
    from stw_lang.parser import CommandResult

    return CommandResult(text)


def _confirm(env: Any, operation: str, target: str) -> bool:
    runtime = _runtime(env)
    if not runtime.config.interactive:
        raise STWError(
            f"Confirmation required before {operation} on {target}. Run this command in the interactive STW shell.",
            code="E303",
        )
    prompt = f"Confirm {operation} on {target}? Type YES to continue: "
    handler = runtime.confirmation_handler
    answer = handler(prompt) if handler else input(prompt)
    return str(answer).strip().upper() == "YES"


def _selected_python(env: Any, line: int | None = None) -> str:
    runtime = _runtime(env)
    selected = runtime.selected_python or sys.executable
    executable = _RUNNER.find("python", selected)
    if not executable or not Path(executable).is_file():
        raise STWError(
            f"Selected Python interpreter is unavailable: {selected}. Use PY CHECK and PY SELECT.",
            code="E301",
            line=line,
        )
    return executable


def _read_command(match: Any, raw_args: str) -> list[str]:
    if match is not None and match.lastindex:
        raw_args = match.group(1) or ""
    return _tokens(raw_args)


def handle_python(env: Any, raw_args: str = "", match: Any = None, **kwargs: Any):
    args = _read_command(match, raw_args)
    if not args:
        raise STWError("Use PY VERSION, PY RUN, PY INSTALL, PY LIST PACKAGES, PY SHOW PACKAGE, PY CHECK, or PY VENV.")
    action = [part.upper() for part in args]
    cwd = env.working_directory

    if action == ["VERSION"]:
        candidates = python_candidates(_RUNNER)
        if not candidates:
            raise STWError("Python was not found. Install Python 3 and ensure it is available on PATH.", code="E301")
        lines = []
        for executable in candidates:
            result = _RUNNER.run(executable, ["--version"])
            lines.append(f"{result.stdout.strip() or result.stderr.strip()} - {executable}")
        return _result("\n".join(lines))

    if action == ["CHECK"]:
        candidates = python_candidates(_RUNNER)
        if not candidates:
            return _result("Python was not found. Install Python 3 from python.org and ensure it is available on PATH.")
        return _result("Python interpreters found:\n" + "\n".join(
            f"{'* ' if str(Path(item).resolve()) == str(Path(_selected_python(env)).resolve()) else '  '}{item}"
            for item in candidates
        ))

    if len(args) == 2 and action[0] == "SELECT":
        chosen = _RUNNER.find("python", args[1])
        if not chosen or not Path(chosen).is_file():
            raise STWError(f"Python interpreter not found: {args[1]}", code="E301")
        version = _RUNNER.run(chosen, ["--version"])
        if version.returncode:
            raise STWError(format_tool_result(version, "Python version check"), code="E301")
        _runtime(env).selected_python = str(Path(chosen).resolve())
        _runtime(env).active_venv = None
        return _result(f"Selected {version.stdout.strip() or version.stderr.strip()} at {_runtime(env).selected_python}")

    if len(args) >= 2 and action[:2] == ["VENV", "CREATE"]:
        if len(args) != 3:
            raise STWError('Usage: PY VENV CREATE "<path>"')
        target = env.resolve_path(args[2])
        if target.exists():
            raise STWError(f"Virtual environment target already exists: {target}", code="E205")
        result = _RUNNER.run(_selected_python(env), ["-m", "venv", str(target)], cwd=cwd)
        if result.returncode:
            raise STWError(format_tool_result(result, "Virtual environment creation"), code="E302")
        return _result(f"Created virtual environment at {target}. Use PY VENV ACTIVATE to select it in STW.")

    if len(args) >= 2 and action[:2] == ["VENV", "ACTIVATE"]:
        if len(args) != 3:
            raise STWError('Usage: PY VENV ACTIVATE "<path>"')
        target = env.resolve_path(args[2]).resolve()
        python = target / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
        if not python.is_file():
            raise STWError(f"No Python virtual environment found at {target}", code="E301")
        _runtime(env).active_venv = target
        _runtime(env).selected_python = str(python)
        return _result(f"STW selected the virtual environment at {target}; the parent terminal environment was not changed.")

    if action == ["VENV", "INFO"]:
        runtime = _runtime(env)
        if not runtime.active_venv:
            return _result(f"No STW virtual environment is selected. Selected Python: {runtime.selected_python}")
        return _result(f"STW virtual environment: {runtime.active_venv}\nPython: {runtime.selected_python}")

    if action == ["LIST", "PACKAGES"]:
        result = _RUNNER.run(_selected_python(env), ["-m", "pip", "list"], cwd=cwd)
        return _result(format_tool_result(result, "Package listing"))

    if len(args) == 3 and action[:2] == ["SHOW", "PACKAGE"]:
        if not _PACKAGE.fullmatch(args[2]):
            raise STWError("Invalid package name.")
        result = _RUNNER.run(_selected_python(env), ["-m", "pip", "show", args[2]], cwd=cwd)
        return _result(format_tool_result(result, f"Package inspection for '{args[2]}'"))

    if len(args) == 2 and action[0] == "INSTALL":
        package = args[1]
        if not _PACKAGE.fullmatch(package):
            raise STWError("Invalid package name. Specify a package name, not a pip option or URL.")
        executable = _selected_python(env)
        target = f"{executable} -m pip install {package}"
        if not _confirm(env, "install Python package", target):
            return _result("Package installation cancelled.")
        result = _RUNNER.run(executable, ["-m", "pip", "install", package], cwd=cwd, timeout=600)
        return _result(format_tool_result(result, f"Package installation for '{package}'"))

    if len(args) >= 2 and action[0] == "RUN":
        script = env.resolve_path(args[1]).resolve()
        if not script.is_file():
            raise STWError(f"Python script not found: {script}", code="E205")
        result = _RUNNER.run(
            _selected_python(env), [str(script), *args[2:]], cwd=cwd, timeout=300,
        )
        return _result(format_tool_result(result, f"Python script '{script}'"))

    raise STWError("Invalid PY command. Use HELP PYTHON for supported syntax.")


def _git_executable(line: int | None = None) -> str:
    executable = _RUNNER.find("git")
    if not executable:
        raise STWError(
            "Git is not installed or is not available on PATH. Install Git for Windows and reopen STW.",
            code="E301",
            line=line,
        )
    return executable


def _git_root(executable: str, cwd: Path, line: int | None = None) -> Path:
    result = _RUNNER.run(executable, ["rev-parse", "--show-toplevel"], cwd=cwd, line=line)
    if result.returncode:
        raise STWError(
            f"'{cwd}' is not inside a Git repository. Run GIT INIT to create one.\n{result.output}",
            code="E304",
            line=line,
        )
    return Path(result.stdout.strip()).resolve()


def handle_git(env: Any, raw_args: str = "", match: Any = None, **kwargs: Any):
    args = _read_command(match, raw_args)
    if not args:
        raise STWError("Use GIT STATUS, INIT, ADD ALL, COMMIT, LOG, BRANCH, PULL, or PUSH.")
    action = [part.upper() for part in args]
    executable = _git_executable()
    cwd = env.working_directory
    if action == ["INIT"]:
        result = _RUNNER.run(executable, ["init"], cwd=cwd)
        return _result(format_tool_result(result, "Git initialization"))

    root = _git_root(executable, cwd)
    command: list[str]
    label: str
    if action == ["STATUS"]:
        command, label = ["status", "--short", "--branch"], "Git status"
    elif action == ["ADD", "ALL"]:
        command, label = ["add", "--all"], "Git staging"
    elif len(args) == 2 and action[0] == "COMMIT":
        if not args[1].strip():
            raise STWError("A commit message cannot be empty.")
        command, label = ["commit", "-m", args[1]], "Git commit"
    elif action == ["LOG"]:
        command, label = ["log", "--oneline", "-n", "10"], "Git history"
    elif action == ["BRANCH"]:
        command, label = ["branch", "-vv"], "Git branches"
    elif len(args) == 3 and action[:2] == ["BRANCH", "CREATE"]:
        checked = _RUNNER.run(executable, ["check-ref-format", "--branch", args[2]], cwd=root)
        if checked.returncode:
            raise STWError(f"Invalid Git branch name '{args[2]}'.\n{checked.output}", code="E305")
        command, label = ["branch", args[2]], f"Git branch creation at '{root}'"
    elif len(args) == 3 and action[:2] == ["BRANCH", "SWITCH"]:
        checked = _RUNNER.run(executable, ["check-ref-format", "--branch", args[2]], cwd=root)
        if checked.returncode:
            raise STWError(f"Invalid Git branch name '{args[2]}'.\n{checked.output}", code="E305")
        if not _confirm(env, "switch Git branch", f"{root} -> {args[2]}"):
            return _result("Git branch switch cancelled.")
        command, label = ["switch", args[2]], f"Git branch switch to '{args[2]}'"
    elif action == ["PULL"]:
        if not _confirm(env, "pull remote changes", str(root)):
            return _result("Git pull cancelled.")
        command, label = ["pull"], "Git pull"
    elif action == ["PUSH"]:
        command, label = ["push"], "Git push"
    else:
        raise STWError("Invalid GIT command. Use HELP GIT for supported syntax.")

    result = _RUNNER.run(executable, command, cwd=root)
    return _result(format_tool_result(result, label))


def _flutter_executable(line: int | None = None) -> str:
    executable = _RUNNER.find("flutter")
    if not executable:
        raise STWError(
            "Flutter SDK was not found on PATH. Install Flutter and add its bin directory to PATH.",
            code="E301",
            line=line,
        )
    return executable


def _flutter_invocation(executable: str, arguments: list[str], line: int | None = None) -> tuple[str, list[str]]:
    launcher = Path(executable)
    if os.name == "nt" and launcher.suffix.lower() in (".bat", ".cmd"):
        sdk_root = launcher.resolve().parent.parent
        dart = sdk_root / "bin" / "cache" / "dart-sdk" / "bin" / "dart.exe"
        snapshot = sdk_root / "bin" / "cache" / "flutter_tools.snapshot"
        if not dart.is_file() or not snapshot.is_file():
            raise STWError(
                "Flutter's Windows batch launcher was found, but its cached Dart runtime or "
                "flutter_tools.snapshot is missing. Complete Flutter's SDK setup and run "
                "'flutter doctor' from a terminal, then retry.",
                code="E301",
                line=line,
            )
        return str(dart), ["--disable-dart-dev", str(snapshot), *arguments]
    return executable, arguments


def _run_flutter(executable: str, arguments: list[str], **kwargs: Any):
    executable, arguments = _flutter_invocation(executable, arguments, kwargs.get("line"))
    return _RUNNER.run(executable, arguments, **kwargs)


def _flutter_project(cwd: Path, line: int | None = None) -> None:
    if not (cwd / "pubspec.yaml").is_file():
        raise STWError(f"'{cwd}' is not a Flutter project (pubspec.yaml is missing).", code="E304", line=line)


def handle_flutter(env: Any, raw_args: str = "", match: Any = None, **kwargs: Any):
    args = _read_command(match, raw_args)
    if not args:
        raise STWError("Use FLUTTER VERSION, DOCTOR, CREATE, RUN, BUILD APK, CLEAN, or PUB GET.")
    action = [part.upper() for part in args]
    executable = _flutter_executable()
    cwd = env.working_directory

    if action == ["VERSION"]:
        result = _run_flutter(executable, ["--version"], cwd=cwd)
        return _result(format_tool_result(result, "Flutter version"))
    if action == ["DOCTOR"]:
        result = _run_flutter(executable, ["doctor", "-v"], cwd=cwd, timeout=120)
        return _result(format_tool_result(result, "Flutter doctor"))
    if len(args) == 2 and action[0] == "CREATE":
        name = args[1]
        if not _PROJECT.fullmatch(name):
            raise STWError("Flutter project names must start with a letter and contain only letters, digits, or underscores.")
        target = cwd / name
        if target.exists():
            raise STWError(f"Flutter project target already exists: {target}", code="E205")
        result = _run_flutter(executable, ["create", name], cwd=cwd, timeout=600)
        return _result(format_tool_result(result, f"Flutter project creation at '{target}'"))

    _flutter_project(cwd)
    if action == ["RUN"]:
        command = ["run"]
        label = "Flutter run"
    elif action == ["BUILD", "APK"]:
        command = ["build", "apk"]
        label = "Flutter APK build"
    elif action == ["CLEAN"]:
        if not _confirm(env, "remove generated Flutter build files", str(cwd / "build")):
            return _result("Flutter clean cancelled.")
        command = ["clean"]
        label = "Flutter clean"
    elif action == ["PUB", "GET"]:
        if not _confirm(env, "install Flutter project dependencies", str(cwd)):
            return _result("Flutter dependency installation cancelled.")
        command = ["pub", "get"]
        label = "Flutter dependency installation"
    else:
        raise STWError("Invalid FLUTTER command. Use HELP FLUTTER for supported syntax.")

    result = _run_flutter(executable, command, cwd=cwd, timeout=600)
    return _result(format_tool_result(result, label))


def handle_interpret(env: Any, raw_args: str = "", match: Any = None, **kwargs: Any):
    args = _read_command(match, raw_args)
    if len(args) != 1:
        raise STWError('Usage: INTERPRET "<natural-language request>"')
    from stw_lang.natural_language import execute_intent

    return execute_intent(args[0], _runtime(env))


def register_workflow_commands(registry: CommandRegistry) -> None:
    for name, handler, example, description in (
        ("PY", handle_python, 'PY RUN "main.py"', "Inspect Python and manage scripts, packages, and virtual environments."),
        ("GIT", handle_git, "GIT STATUS", "Run common Git operations in the current repository."),
        ("FLUTTER", handle_flutter, "FLUTTER DOCTOR", "Inspect and manage Flutter projects and builds."),
        ("INTERPRET", handle_interpret, 'INTERPRET "Create a folder called MyProject"', "Translate a small allowlisted set of natural-language requests to validated STW commands."),
    ):
        registry.register(
            names=[name],
            handler=handler,
            description=description,
            example=example,
            category="Developer Workflows",
            pattern=rf"{name}(?:\s+(.+))?",
        )
