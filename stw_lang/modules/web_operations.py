"""stwWebOperations module for STW Lang 2.0 (Research, Scraping & Web Utilities)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from stw_lang.errors import STWError
from stw_lang.modules.base import STWModule
from stw_lang.reporter import write_report
from stw_lang.scraper import Research, research
from stw_lang.stdlib import web


class STWWebOperations(STWModule):
    """Web research, scraping, extraction, and report generation module."""

    name: str = "stwWebOperations"
    description: str = "Web research, scraping, extraction, and report generation module"

    def __init__(self) -> None:
        super().__init__()
        self.last_research_result: Research | None = None

    def perform_research(
            self,
            topic: str,
            destination: str | Path | None = None,
            runtime: Any = None,
            deep: bool = False,
    ) -> tuple[Path, Path | None]:
        """Research a topic, creating missing destination directories automatically.

        Returns (markdown_path, pdf_path_or_none).
        """
        from stw_lang.llm_refiner import refine_markdown_file, refine_research_query

        if not topic or not str(topic).strip():
            raise STWError("RESEARCH requires a non-empty topic.")

        if destination:
            dest_str = str(destination).strip().replace("\\", "/").strip('"\'')
            target_dir = Path(dest_str).expanduser().resolve()
        else:
            target_dir = Path.cwd().resolve()

        # 1. Pre-scrape LLM query refinement
        refined_topic = refine_research_query(str(topic).strip())

        # 2. Execute scraper and write initial Markdown
        res = research(refined_topic, deep=deep)
        self.last_research_result = res

        pdf_module = None
        if runtime is not None:
            module_manager = getattr(runtime, "module_manager", None)
            if module_manager and module_manager.is_module_loaded("stwPDFOperations"):
                pdf_module = module_manager.get_module("stwPDFOperations")

        _, md_path = write_report(
            res,
            directory=target_dir,
            generate_pdf=False,
            overwrite=False,
        )

        # 3. Post-scrape sequential chunk-by-chunk Markdown refinement
        refine_markdown_file(md_path, topic=refined_topic)

        if pdf_module is None:
            return md_path, None

        # 4. Build PDF from the refined Markdown
        pdf_path = pdf_module.create_pdf(
            source=md_path,
            location=target_dir,
            output=f"{md_path.stem}.pdf",
            theme="hero",
            title=f"{res.topic} | STW Lang Research Report",
        )
        return md_path, pdf_path

    def search_web(self, query: str) -> None:
        """Open web browser search for query."""
        web.srch_web(query)

    def search_youtube(self, query: str) -> None:
        """Open YouTube search for query."""
        web.yt_search(query)
