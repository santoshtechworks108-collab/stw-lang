"""Standard Library - UI and Terminal display formatting for STW Lang 2.0."""

from __future__ import annotations

from rich.console import Console
from rich.panel import Panel
from rich.text import Text

from stw_lang import __version__


def format_panel(text: str, title: str = "STW Lang", border_style: str = "cyan") -> Panel:
    """Format a styled panel for terminal output."""
    return Panel(Text(text), title=title, border_style=border_style)


def format_banner() -> Panel:
    """Format standard STW Lang banner."""
    title = Text()
    title.append("STW ", style="bold white")
    title.append("Lang", style="bold cyan")
    title.append(f" v{__version__}", style="bright_blue")
    body = Text()
    body.append("Presented by Santosh TechWorks", style="bold white")
    body.append(" | Engineered for Human-Friendly Automation", style="dim")
    body.append("\n\n")
    body.append("HELP", style="cyan")
    body.append("  |  ")
    body.append("CRT FILE <name>", style="cyan")
    body.append("  |  ")
    body.append('RESEARCH "<topic>"', style="cyan")
    body.append("  |  ")
    body.append("EXIT / QUIT / BYE", style="cyan")
    return Panel(body, title=title, border_style="blue", padding=(1, 2))
