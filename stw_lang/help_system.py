"""Built-in command reference and README generator for STW Lang 2.0."""

from __future__ import annotations

from difflib import get_close_matches
from pathlib import Path

from stw_lang import __version__
from stw_lang.errors import STWError


def _get_commands() -> dict[str, tuple[str, str]]:
    from stw_lang.commands import register_all_commands
    from stw_lang.registry import CommandRegistry

    registry = register_all_commands()
    return registry.get_reference_dict()


def help_text(command: str | None = None) -> str:
    commands = _get_commands()
    if command:
        key = command.strip().upper()
        workflow_prefixes = {
            "PYTHON": "PY",
            "GIT": "GIT",
            "FLUTTER": "FLUTTER",
            "DEVELOPER": None,
        }
        category_names = {"FILE": "Filesystem", "FILESYSTEM": "Filesystem", "SYSTEM": "System"}
        if key in category_names:
            from stw_lang.commands import register_all_commands
            from stw_lang.registry import CommandRegistry

            registry = register_all_commands(CommandRegistry())
            specs = [
                spec for spec in registry.list_commands()
                if spec.category == category_names[key]
            ]
            return "\n\n".join(
                f"{spec.primary_name}\n{spec.description}\n\nSyntax / example:\n  {spec.example}"
                for spec in specs
            )
        if key == "LANGUAGE":
            return (
                "LANGUAGE\n"
                "STW supports SET/SHOW, IF/ELSE/END IF, REPEAT/END REPEAT, "
                "FOR EACH/END FOR, WHILE/END WHILE, FUNCTION/CALL/END FUNCTION, "
                "and ASSIGNMENT: ... SAVE blocks.\n\n"
                "Examples:\n"
                "  SET count TO 1\n"
                "  IF count > 0\n    SHOW count\n  END IF"
            )
        if key == "UI":
            return (
                "UI\n"
                "Desktop applications use the optional PySide6 backend. Supported syntax includes "
                "Stw.main(), CRT WINDOW, DEVICE desktop, window sizing/themes, labels, buttons, "
                "inputs, checkboxes, dropdowns, list/grid layouts, positioning, click/change handlers, "
                "dialogs, and RUN APPLICATION.\n\n"
                "Example:\n"
                '  Stw.main()\n  CRT WINDOW "My Application"\n'
                '  ADD BUTTON "Submit" AS submit\n'
                '  ON CLICK submit\n    SHOW MESSAGE "Done"\n  END CLICK\n'
                "  RUN APPLICATION"
            )
        if key in workflow_prefixes:
            prefix = workflow_prefixes[key]
            from stw_lang.commands import register_all_commands
            from stw_lang.registry import CommandRegistry

            registry = register_all_commands(CommandRegistry())
            specs = [
                spec for spec in registry.list_commands()
                if spec.primary_name in (("PY", "GIT", "FLUTTER", "INTERPRET") if prefix is None else (prefix,))
            ]
            return "\n\n".join(
                f"{spec.primary_name}\n{spec.description}\n\nSyntax / example:\n  {spec.example}"
                for spec in specs
            )
        matches = [name for name in commands if name == key or key in name.split(" / ")]
        if not matches:
            suggestions = get_close_matches(key, commands.keys(), n=3, cutoff=0.45)
            suffix = f" Did you mean: {', '.join(suggestions)}?" if suggestions else ""
            raise STWError(f"No help is available for '{command}'. Run HELP to list commands.{suffix}")
        name = matches[0]
        description, example = commands[name]
        return f"{name}\n{description}\n\nSyntax / example:\n  {example}"
    rows = [f"STW Lang v{__version__} command reference", ""]
    for name, (description, example) in commands.items():
        rows.extend([f"{name} — {description}", f"  {example}"])
    rows.extend([
        "",
        "Run `stw -c \"HELP\"` for command-line help, or `stw <script.stw>` to run a script.",
        "Keywords are case-insensitive; quoted filenames and content preserve their case.",
    ])
    return "\n".join(rows)


def readme_text() -> str:
    return f"""# STW Lang

![Santosh TechWorks Developer Icon](assets/Santosh_TechWorks_Developer_Icon_512.png)

**STW Lang (`stw`)** is a human-friendly automation language and command-line
tool, presented by **Santosh TechWorks** and authored by **Santosh Choubey**.

> Engineered for Human-Friendly Automation

## Installation

### Install from PyPI

```powershell
python -m pip install stw-lang
```

### Install from source

```powershell
python -m pip install .
```

### Standalone executable

Install the build dependencies and run `python scripts/build_installer.py`.
The generated executable is placed in `dist/`. See
[`scripts/README.md`](scripts/README.md) for packaging notes.

## Start the CLI

Run `stw` to open the interactive shell, `stw -c "HELP"` to execute one
command, or `stw path\\to\\script.stw` to execute a script.

```text
stw > HELP
stw > CRT FILE "notes.txt" WITH "Initial content"
stw > READ "notes.txt"
```

## Commands

| Command | Purpose | Example |
|---|---|---|
| `CRT FILE <filename> [WITH <content>]` | Create a file and its parent directories. | `CRT FILE "notes.txt" WITH "Initial content"` |
| `WRITE <filename> WITH <content>` | Replace a file's contents. | `WRITE "notes.txt" WITH "Updated"` |
| `APPEND <filename> WITH <content>` | Append to a file. | `APPEND "notes.txt" WITH "More"` |
| `READ <filename>` | Display a UTF-8 text file. | `READ "notes.txt"` |
| `RESEARCH <topic> [TO <directory>]` / `REPORT ...` | Collect relevant English sources and generate PDF + Markdown reports. Script reports default beside the script. | `RESEARCH "solar energy" TO "reports"` |
| `GEN README` | Generate this command and installation reference in the current directory. | `GEN README` |
| `HELP [command]` | Show the command reference. | `HELP CRT FILE` |
| `CLEAR` | Clear the terminal. | `CLEAR` |
| `EXIT` / `QUIT` / `BYE` | Exit the interactive shell. | `BYE` |

Keywords are case-insensitive. Quoted filenames and content preserve case.
Use quotes when a filename or content includes spaces.

## Scripts

Create a `.stw` file with one command per line. Blank lines and lines beginning
with `#` are ignored.

```stw
CRT FILE "output/notes.txt" WITH "Created by STW Lang"
APPEND "output/notes.txt" WITH "\\nA second line"
READ "output/notes.txt"
```

Then run `stw examples.stw`.

## Research reports

`RESEARCH "topic"` queries Wikipedia and English-language web search (with a
Bing RSS fallback), filters results for topic relevance, and writes a branded
`<topic>_Report.pdf` and `<topic>_Report.md`. Reports from `.stw` scripts default
to the script's directory; REPL and `-c` reports default to the current working
directory. Add `TO "reports"` to choose a destination. Reports show their sources
and distinguish collected excerpts from verified conclusions. Internet access
is required.

## Development

```powershell
python -m pip install -r requirements.txt
python -m stw_lang.cli --version
```

## Brand

Presented by **Santosh TechWorks**.  
Author: **Santosh Choubey**.  
Version: **{__version__}**.
"""


def generate_readme(directory: Path | None = None) -> Path:
    path = (directory or Path.cwd()) / "README.md"
    try:
        path.write_text(readme_text(), encoding="utf-8")
    except OSError as exc:
        raise STWError(f"Could not generate {path}: {exc}") from exc
    return path
