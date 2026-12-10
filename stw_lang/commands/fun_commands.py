"""Tweakable fun and humor commands for STW Lang 2.0."""

from __future__ import annotations

import re
from typing import Any

from stw_lang.registry import CommandRegistry


def _normalize_spaced_flags(text: str) -> str:
    """Collapse lexer-spaced flag tokens like '- - hindi - lang - - Teacher & Students' back into '--hindi-lang --Teacher&Students'."""
    # Collapse '- - ' -> '--'
    text = re.sub(r"(?:(?<=\s)|^)-\s+-\s*", "--", text)
    # Collapse spaces around '-' and '&' inside --flag tokens (e.g., '--hindi - lang' -> '--hindi-lang')
    while re.search(r"(--[A-Za-z0-9_&\-]+)\s*([\-&])\s*([A-Za-z0-9_&\-]+)", text):
        text = re.sub(r"(--[A-Za-z0-9_&\-]+)\s*([\-&])\s*([A-Za-z0-9_&\-]+)", r"\1\2\3", text)
    return text


def _parse_joke_args(raw: str, env: Any = None) -> tuple[str, list[str]]:
    """Extract optional topic string and all --flag modifiers from raw command args."""
    text = _normalize_spaced_flags((raw or "").strip())

    # Extract all --modifier tokens (e.g., --hindi-lang, --Teacher&Students)
    flags = re.findall(r"--([A-Za-z0-9_&\-]+)", text)
    # Remove flags from text to isolate any remaining topic or quoted string
    topic_part = re.sub(r"--[A-Za-z0-9_&\-]+", "", text).strip()

    # Strip optional leading "ON" / "ABOUT" (e.g., TELL ME JOKES ON "Python" --hindi-lang)
    topic_part = re.sub(r"^(?:ON|ABOUT)\s+", "", topic_part, flags=re.IGNORECASE).strip()

    if len(topic_part) >= 2 and topic_part[0] == topic_part[-1] and topic_part[0] in {'"', "'"}:
        topic_part = topic_part[1:-1]
    elif topic_part and env is not None and env.has(topic_part):
        topic_part = str(env.get(topic_part))

    if env is not None and topic_part:
        topic_part = re.sub(
            r"\[([A-Za-z_]\w*)\]",
            lambda m: str(env.get(m.group(1))) if env.has(m.group(1)) else m.group(0),
            topic_part,
        )

    return topic_part, flags


def handle_joke(env: Any, raw_args: str = "", match: Any = None, **kwargs) -> Any:
    from stw_lang.modules.jokes import STWJokes
    from stw_lang.parser import CommandResult
    from stw_lang.runtime import Runtime

    runtime = getattr(env, "runtime", None) or Runtime.get_instance()
    mod_mgr = getattr(runtime, "module_manager", None)

    if mod_mgr is not None:
        if not mod_mgr.is_module_loaded("stwJokes"):
            mod_mgr.load_module("stwJokes", runtime=runtime)
        jokes_mod = mod_mgr.get_module("stwJokes")
    else:
        jokes_mod = runtime.load_module("stwJokes")

    if not isinstance(jokes_mod, STWJokes):
        jokes_mod = STWJokes()

    raw_str = raw_args.strip()
    if not raw_str and match and getattr(match, "lastindex", 0) and match.group(1):
        raw_str = match.group(1).strip()

    topic, flags = _parse_joke_args(raw_str, env=env)
    joke_text = jokes_mod.get_joke(topic=topic, flags=flags)
    return CommandResult(joke_text)


def register_fun_commands(registry: CommandRegistry) -> None:
    registry.register(
        names=["JOKE", "TELL JOKE", "TELL ME JOKE", "TELL ME JOKES"],
        handler=handle_joke,
        description="Tell a joke with optional topic and --flag modifiers (e.g. --hindi-lang --Teacher&Students).",
        example="TELL me Jokes --hindi-lang --Teacher&Students",
        category="Fun",
        pattern=r"(?:TELL\s+(?:ME\s+)?)?JOKES?(?:\s+(.+))?",
    )