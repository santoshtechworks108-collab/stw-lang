"""Interactive STW shell with sub-mode support for STW Lang 2.0."""

from __future__ import annotations

from pathlib import Path
import re

from prompt_toolkit import PromptSession
from prompt_toolkit.history import FileHistory
from rich.console import Console
from rich.panel import Panel
from rich.text import Text

from stw_lang.errors import STWError
from stw_lang.interpreter import Interpreter
from stw_lang.runtime import Runtime


def _block_start(line: str) -> str | None:
    upper = line.strip().upper()
    if re.match(r"ON\s+WINDOW\s+CLOSE$", upper):
        return "CLOSE"
    if re.match(r"ON\s+(?:CLICK|CHANGE)\b", upper):
        return "CLICK" if "CLICK" in upper.split() else "CHANGE"
    if re.match(r"ADD\s+BUTTONS\s+IN\b", upper):
        return "BUTTONS"
    for starter, closer in (
        (r"IF\b", "IF"), (r"REPEAT\b", "REPEAT"), (r"FOR\b", "FOR"),
        (r"WHILE\b", "WHILE"), (r"FUNCTION\b", "FUNCTION"),
    ):
        if re.match(starter, upper):
            return closer
    return None


def _block_end(line: str) -> str | None:
    match = re.match(r"^\s*END\s+(IF|REPEAT|FOR|WHILE|FUNCTION|CLICK|CHANGE|CLOSE|BUTTONS)\b", line, re.IGNORECASE)
    return match.group(1).upper() if match else None


def run_repl(console: Console, debug: bool = False) -> int:
    history_path = Path.home() / ".stw_lang_history"
    session = PromptSession(history=FileHistory(str(history_path)))
    console.print("[dim]Type HELP to explore STW. Use EXIT, QUIT, BYE, or Ctrl+D to leave.[/dim]")

    runtime = Runtime.get_instance()
    runtime.config.interactive = True
    runtime.confirmation_handler = session.prompt
    interpreter = Interpreter(runtime=runtime)

    accumulating_assignment = False
    assignment_lines: list[str] = []
    pending_block: list[str] = []
    block_stack: list[str] = []
    in_data_mode = False

    def reset_block_state():
        nonlocal accumulating_assignment, assignment_lines, pending_block, block_stack, in_data_mode
        accumulating_assignment = False
        assignment_lines = []
        pending_block = []
        block_stack = []
        in_data_mode = False

    while True:
        try:
            cwd = runtime.current_env.working_directory
            prompt_str = (
                f"data [{cwd}] > " if in_data_mode else
                f"assignment [{cwd}] > " if accumulating_assignment else
                f"stw [{cwd}] > "
            )
            line = session.prompt(prompt_str).strip()

            if not line:
                continue

            upper_line = line.upper()

            if pending_block:
                pending_block.append(line)
                nested = _block_start(line)
                if nested:
                    block_stack.append(nested)
                ending = _block_end(line)
                if ending:
                    if block_stack and ending == block_stack[-1]:
                        block_stack.pop()
                    else:
                        expected = block_stack[-1] if block_stack else "NONE"
                        console.print(f"[bold red]Error:[/bold red] Mismatched block terminator 'END {ending}' (expected 'END {expected}').")
                        reset_block_state()
                        continue
                if not block_stack:
                    full_source = "\n".join(pending_block)
                    reset_block_state()
                    result = interpreter.execute_source(full_source)
                    if result.output:
                        console.print(Panel(Text(result.output), border_style="cyan", title="STW Lang"))
                continue

            closer = _block_start(line)
            if closer:
                pending_block = [line]
                block_stack = [closer]
                continue

            # Handle ASSIGNMENT mode transition
            if upper_line in ("ASSIGNMENT:", "ASSIGNMENT") and not accumulating_assignment:
                accumulating_assignment = True
                assignment_lines = ["ASSIGNMENT:"]
                console.print("[dim]Entered ASSIGNMENT mode. Type assignments and enter SAVE when finished.[/dim]")
                continue

            if accumulating_assignment:
                if upper_line == "SAVE":
                    assignment_lines.append("SAVE")
                    full_block = "\n".join(assignment_lines)
                    reset_block_state()
                    result = interpreter.execute_source(full_block)
                    if result.output:
                        console.print(Panel(Text(result.output), border_style="green", title="STW Lang"))
                else:
                    assignment_lines.append(line)
                continue

            # Handle MANIPULATE DATA mode transition
            if upper_line in ("MANIPULATE DATA:", "MANIPULATE DATA") and not in_data_mode:
                in_data_mode = True
                console.print("[dim]Entered MANIPULATE DATA mode. Type data commands (SHOW, UPDATE, ADD, REMOVE, CLEAR) and enter OVER when finished.[/dim]")
                continue

            if in_data_mode:
                if upper_line == "OVER":
                    in_data_mode = False
                    console.print("[dim]Exited MANIPULATE DATA mode.[/dim]")
                    continue

            result = interpreter.execute_line(line)
            if result.clear_screen:
                console.clear()
            elif result.output:
                console.print(Panel(Text(result.output), border_style="cyan", title="STW Lang"))
            if result.should_exit:
                console.print("[dim]STW Lang session closed.[/dim]")
                return 0

        except KeyboardInterrupt:
            reset_block_state()
            console.print("\n[dim]Cancelled current block / input buffer.[/dim]")
        except EOFError:
            console.print("\n[dim]STW Lang session closed.[/dim]")
            return 0
        except STWError as exc:
            reset_block_state()
            console.print(f"[bold red]Error:[/bold red] {exc}")
        except Exception as exc:
            reset_block_state()
            if debug:
                raise
            console.print(f"[bold red]Error:[/bold red] {exc}")
