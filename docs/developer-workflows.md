# STW developer workflows

STW integrates developer tools through `stw_lang.developer_tools.ToolRunner`.
It discovers tools from `PATH` or an explicit environment override and always
invokes them with an argument list and `shell=False`. Tool output and non-zero
exit codes are returned to STW; a process timeout is reported as `E302`.

Executable overrides:

| Tool | Environment variable |
|---|---|
| Python | `STW_PYTHON_EXECUTABLE` |
| Git | `STW_GIT_EXECUTABLE` |
| Flutter | `STW_FLUTTER_EXECUTABLE` |

## Python

```stw
PY VERSION
PY CHECK
PY SELECT "C:\Python\python.exe"
PY RUN "main.py"
PY INSTALL "requests"
PY LIST PACKAGES
PY SHOW PACKAGE "requests"
PY VENV CREATE ".venv"
PY VENV ACTIVATE ".venv"
PY VENV INFO
```

`PY VERSION` lists detected interpreters and locations. STW starts with the
same interpreter running STW; it does not switch environments implicitly.
`PY SELECT` changes the interpreter used for subsequent Python actions within
that STW runtime. Virtual-environment activation has the same STW-only scope
and does not mutate the parent terminal. Installing a package requires an
interactive `YES` confirmation and package names cannot be pip options or
URLs. Python script arguments are passed as separate process arguments.

## Git

```stw
GIT STATUS
GIT INIT
GIT ADD ALL
GIT COMMIT "Initial commit"
GIT LOG
GIT BRANCH
GIT BRANCH CREATE "feature/demo"
GIT BRANCH SWITCH "feature/demo"
GIT PULL
GIT PUSH
```

Except for `GIT INIT`, operations require a Git working tree and report its
resolved root. `GIT PULL` displays the target and requires an interactive
confirmation. Branch switches also require confirmation; Git validates branch
names before use. `GIT PUSH` uses the normal configured Git remote and
credential helpers; STW does not offer force-push or history-rewriting
commands.

## Flutter

```stw
FLUTTER VERSION
FLUTTER DOCTOR
FLUTTER CREATE "MyApp"
FLUTTER RUN
FLUTTER BUILD APK
FLUTTER CLEAN
FLUTTER PUB GET
```

Project operations require `pubspec.yaml`. Creation rejects an existing
destination. `FLUTTER CLEAN` and `FLUTTER PUB GET` require interactive
confirmation because they remove generated files or install dependencies.
`FLUTTER DOCTOR` reports SDK and platform dependencies; Flutter being present
does not imply Android Studio, an Android SDK, or Java is installed.

## Deterministic intent adapter

Natural-language support is optional and offline. Use `INTERPRET` with a
quoted request. The current allowlist recognizes folder creation, finding
Python files in the current directory, and opening an explicitly named
application with “open my …”. It converts requests to existing STW commands,
parses and validates the generated command, and executes it through the
current interpreter. Unsupported requests are rejected; this adapter does not
invoke AI services or execute generated Python/shell code.

## REPL

The interactive prompt stores command history in `~/.stw_lang_history`.
Multiline conditionals, loops, functions, UI event handlers, and button-list
blocks can be entered until their matching `END` line. Ctrl+C cancels the
current multiline block.
