"""STW Lang command-line interface for STW 2.0."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

from rich.console import Console
from rich.panel import Panel
from rich.text import Text

from stw_lang import __version__
from stw_lang.errors import STWError
from stw_lang.interpreter import Interpreter
from stw_lang.parser import Parser, execute_command, parse_program
from stw_lang.runtime import Runtime, RuntimeConfig
from stw_lang.scripting.loader import load_script


def _banner(console: Console) -> None:
    title = Text()
    title.append("STW ", style="bold white")
    title.append("Lang", style="bold cyan")
    title.append(f" v{__version__}", style="bright_blue")
    body = Text()
    body.append("Presented by Santosh TechWorks", style="bold white")
    body.append("\nAuthor: Santosh Choubey", style="dim")
    body.append("\nEngineered for Human-Friendly Automation", style="dim")
    body.append("\n\n")
    body.append("HELP", style="cyan")
    body.append("  |  ")
    body.append("CRT FILE <name>", style="cyan")
    body.append("  |  ")
    body.append('RESEARCH "<topic>"', style="cyan")
    body.append("  |  ")
    body.append("EXIT / QUIT / BYE", style="cyan")
    console.print(Panel(body, title=title, border_style="blue", padding=(1, 2)))


def main(argv: list[str] | None = None) -> int:
    args_list = argv if argv is not None else sys.argv[1:]
    console = Console()

    # Handle subcommands: 'run', 'check', or 'doctor'
    subcommand = None
    if args_list and args_list[0] in ("run", "check", "doctor"):
        subcommand = args_list[0]
        args_list = args_list[1:]

    parser = argparse.ArgumentParser(
        prog="stw",
        description="Human-friendly automation language by Santosh TechWorks.",
        epilog='Examples: stw -c "HELP"   |   stw project.stw   |   stw doctor',
    )
    parser.add_argument("script", nargs="?", help="execute a .stw script")
    parser.add_argument("script_args", nargs="*", help="arguments passed to the script")
    parser.add_argument("-c", "--command", help="execute a single STW command")
    parser.add_argument("--debug", action="store_true", help="show Python tracebacks on unexpected errors")
    parser.add_argument("--version", action="version", version=f"stw {__version__}")
    parsed = parser.parse_args(args_list)

    _banner(console)

    try:
        from stw_lang.bootstrap import maybe_initialize

        maybe_initialize(console)

        runtime = Runtime.reset_instance(RuntimeConfig(debug=parsed.debug))
        interpreter = Interpreter(runtime=runtime)

        if subcommand == "doctor":
            doc_cmd = "STW DOCTOR " + " ".join(args_list) if args_list else "STW DOCTOR"
            result = interpreter.execute_line(doc_cmd)
            if result.output:
                console.print(Text(result.output))
            return 0

        if subcommand == "run" and not parsed.script:
            raise STWError("The 'run' command requires a .stw script file.")

        # 'check' subcommand syntax validation
        if subcommand == "check":
            if not parsed.script:
                raise STWError("The 'check' command requires a .stw script file.")
            script_path = Path(parsed.script).expanduser()
            loaded = load_script(script_path)
            source = loaded.source if loaded.source is not None else "\n".join(sl.text for sl in loaded.lines)
            parse_program(source)
            console.print(f"[bold green]Syntax OK:[/bold green] '{script_path}' validated successfully with zero errors.")
            return 0

        if parsed.command is not None and parsed.script:
            raise STWError("Choose either a script file or -c, not both.")

        runtime = Runtime.reset_instance(RuntimeConfig(debug=parsed.debug))
        interpreter = Interpreter(runtime=runtime)

        if parsed.command is not None:
            result = interpreter.execute_line(parsed.command)
            if result.output:
                console.print(Text(result.output))
            if result.clear_screen:
                console.clear()
            return 0

        if parsed.script:
            script_path = Path(parsed.script).expanduser()
            # Store script arguments in environment as $ARGS
            runtime.global_env.set("$ARGS", parsed.script_args)
            result = interpreter.run_script_file(script_path, in_current=True)
            if result.output:
                console.print(Text(result.output))
            if result.clear_screen:
                console.clear()
            return 0

        from stw_lang.repl import run_repl

        return run_repl(console, debug=parsed.debug)

    except STWError as exc:
        Console(stderr=True).print(Text(f"Error: {exc}", style="bold red"))
        return 2
    except Exception as exc:
        if parsed.debug:
            raise
        Console(stderr=True).print(
            Text(f"Error: {exc} (use --debug for a traceback)", style="bold red")
        )
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
