"""Web and research command handlers for STW Lang 2.0."""

from __future__ import annotations

from pathlib import Path
import re
from typing import Any

from stw_lang.errors import STWError
from stw_lang.registry import CommandRegistry
from stw_lang.stdlib import web

_VALUE = r'(?:"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\'|.+?)'
_QUOTED_VALUE = r'(?:"(?:\\.|[^"\\])*"|\'(?:\\.|[^\'\\])*\')'


def _decode(value: str, env: Any = None) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in {'"', "'"}:
        body = value[1:-1]
        value = re.sub(r"\\([\\\"'])", r"\1", body)

    if env is not None:
        def replace_var(m: re.Match) -> str:
            var_name = m.group(1)
            if env.has(var_name):
                return str(env.get(var_name))
            return m.group(0)

        value = re.sub(r"\[([A-Za-z_]\w*)\]", replace_var, value)

    return value


def handle_research(env: Any, raw_args: str = "", match: Any = None, report_directory: Path | None = None, **kwargs) -> Any:
    from stw_lang.llm_refiner import refine_markdown_file, refine_research_query
    from stw_lang.parser import CommandResult
    from stw_lang.reporter import write_pdf, write_report
    from stw_lang.scraper import research

    raw_str = raw_args.strip()
    if not raw_str and match:
        raw_str = match.group(0)
        raw_str = re.sub(r"^(?:RESEARCH|REPORT)\s+", "", raw_str, flags=re.IGNORECASE).strip()

    topic_str = ""
    dir_str = ""

    to_match = re.search(r"\s+TO\s+", raw_str, re.IGNORECASE)
    if to_match:
        topic_part = raw_str[:to_match.start()].strip()
        dir_part = raw_str[to_match.end():].strip()
    else:
        topic_part = raw_str
        dir_part = ""

    def _is_identifier(s: str) -> bool:
        s = s.strip()
        if not s or (s.startswith(('"', "'")) and s.endswith(('"', "'"))):
            return False
        return True

    if _is_identifier(topic_part) and env and env.has(topic_part):
        topic_str = str(env.get(topic_part))
    elif topic_part:
        topic_str = _decode(topic_part, env=env)
    elif env and env.has("Topic"):
        topic_str = str(env.get("Topic"))

    if not topic_str and match and getattr(match, "lastindex", 0) and match.group(1):
        topic_str = _decode(match.group(1), env=env)

    if not topic_str:
        raise STWError('Syntax error in RESEARCH. Usage: RESEARCH "<topic>" [TO "<directory>"]')

    if _is_identifier(dir_part) and env and env.has(dir_part):
        dir_str = str(env.get(dir_part))
    elif dir_part:
        dir_str = _decode(dir_part, env=env)
    elif env and env.has("Output_Directory"):
        dir_str = str(env.get("Output_Directory"))
        dir_str = str(env.get("Output_Directory"))

    target = report_directory or getattr(env, "report_directory", None) or env.working_directory
    if dir_str:
        output_path = Path(dir_str).expanduser()
        target = output_path if output_path.is_absolute() else target / output_path

    target.mkdir(parents=True, exist_ok=True)

    refined_topic = refine_research_query(topic_str)

    # 1. Scrape using the refined educational query and generate initial Markdown
    report_data = research(refined_topic)
    pdf_path, md_path = write_report(
        report_data,
        directory=target,
        generate_pdf=False,
        overwrite=True,
    )

    # 2. Sequentially review and refine the generated Markdown section-by-section
    refine_markdown_file(md_path, topic=refined_topic)

    # 3. Render the final PDF from the refined Markdown file
    final_pdf = write_pdf(
        source_content_or_path=md_path,
        location=target,
        output_filename=pdf_path.name,
        theme_name="hero",
        title=f"{report_data.topic} | STW Lang Research Report",
        overwrite=True,
    )

    slug_topic = md_path.stem
    output_lines = [
        f"Sobha is refining the keywords of {topic_str} for serving better results",
        "Processed the Query to stwPipelines",
        "Crawling sites for data extractions",
        "Running the scrapper",
        "Cooking Delicious Beautiful soup",
        "Reporter is adding your ingredients",
        "Serving Preview Soup",
        f"{slug_topic}.md is generated",
        f"Breaking the {slug_topic}.md into chunks to feed Sobha for further checks, refinement, formatting and final touch.",
        "Sobha is Working...",
        f"Research reports generated:\n  PDF      {final_pdf}\n  Markdown {md_path}"
    ]

    return CommandResult("\n".join(output_lines))

def handle_srch(env: Any, raw_args: str = "", match: Any = None, **kwargs) -> Any:
    from stw_lang.parser import CommandResult

    m = match
    if not m or not m.group(1):
        line = f"SRCH {raw_args}".strip()
        m = re.fullmatch(r"(?:SRCH|SEARCH)\s+(" + _VALUE + r")", line, flags=re.IGNORECASE | re.DOTALL)

    if not m or not m.group(1):
        raise STWError('Syntax error in SRCH. Usage: SRCH "<search_query>"')

    query = _decode(m.group(1), env=env)
    web.srch_web(query)
    return CommandResult(f"Opened web browser search for: '{query}' [Requires Internet Access]")


def handle_yt(env: Any, raw_args: str = "", match: Any = None, **kwargs) -> Any:
    from stw_lang.parser import CommandResult

    m = match
    if not m or not m.group(1):
        line = f"YT {raw_args}".strip()
        m = re.fullmatch(r"(?:YT|YOUTUBE)\s+(" + _VALUE + r")", line, flags=re.IGNORECASE | re.DOTALL)

    if not m or not m.group(1):
        raise STWError('Syntax error in YT. Usage: YT "<video_query>"')

    query = _decode(m.group(1), env=env)
    web.yt_search(query)
    return CommandResult(f"Opened YouTube video search for: '{query}' [Requires Internet Access]")

def handle_llm(env: Any, raw_args: str = "", match: Any = None, **kwargs) -> Any:
    import os
    from stw_lang.llm_refiner import LLMRefinerConfig
    from stw_lang.parser import CommandResult

    arg = (raw_args or "").strip().upper()
    if not arg and match and getattr(match, "lastindex", 0) and match.group(1):
        arg = match.group(1).strip().upper()

    if arg in {"ON", "ENABLE", "ENABLED", "TRUE", "1"}:
        os.environ["STW_LLM_ENABLED"] = "true"
        return CommandResult("Sobha AI LLM Refiner mode is ON")
    elif arg in {"OFF", "DISABLE", "DISABLED", "FALSE", "0"}:
        os.environ["STW_LLM_ENABLED"] = "false"
        return CommandResult("Sobha AI LLM Refiner mode is OFF")

    cfg = LLMRefinerConfig.from_env()
    status = "ON" if cfg.enabled else "OFF"
    return CommandResult(
        f"STW LLM Refiner: {status}\n"
        f"  Model      {cfg.model}\n"
        f"  Endpoint   {cfg.base_url}\n"
        f"  Chunk Size {cfg.max_chunk_chars} chars\n"
        f"  Timeout    {cfg.timeout_seconds}s"
    )

def register_web_commands(registry: CommandRegistry) -> None:
    registry.register(
        names=["RESEARCH", "REPORT"],
        handler=handle_research,
        description="Research a topic and generate PDF and Markdown reports.",
        example='RESEARCH "renewable energy" TO "reports"',
        category="Research",
        pattern=r"(?:RESEARCH|REPORT)\s+(.+)",
    )
    registry.register(
        names=["SRCH", "SEARCH"],
        handler=handle_srch,
        description="Open web browser search for query.",
        example='SRCH "Python automation"',
        category="Web",
        pattern=r"(?:SRCH|SEARCH)\s+(" + _VALUE + r")",
    )
    registry.register(
        names=["YT", "YOUTUBE"],
        handler=handle_yt,
        description="Open YouTube search for video query.",
        example='YT "Flutter development"',
        category="Web",
        pattern=r"(?:YT|YOUTUBE)\s+(" + _VALUE + r")",
    )
    registry.register(
        names=["LLM"],
        handler=handle_llm,
        description="Control the LLM refiner.",
        example='LLM STATUS',
        category="Web",
        pattern=r"(?:LLM)(?:\s+(.+))?",
    )

