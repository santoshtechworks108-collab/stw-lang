"""stwPDFOperations module for STW Lang 2.0 (PDF Creation, Formatting & Themes)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from stw_lang.modules.base import STWModule
from stw_lang.reporter import write_pdf, get_theme, THEMES


class STWPDFOperations(STWModule):
    """PDF creation, formatting, rendering, and visual asset integration module."""

    name: str = "stwPDFOperations"
    description: str = "PDF creation, themes, formatting, and asset integration module"

    def create_pdf(
        self,
        source: str | Path,
        location: str | Path | None = None,
        output: str | None = None,
        theme: str = "hero",
        assets: str | Path | dict[str, Any] | None = None,
        title: str = "Document",
    ) -> Path:
        """Create a PDF document from source content or file using themes and optional assets."""
        return write_pdf(
            source_content_or_path=source,
            location=location,
            output_filename=output,
            theme_name=theme,
            assets=assets,
            title=title,
        )

    def get_supported_themes(self) -> list[str]:
        """Return list of supported visual themes ('hero', 'professional', 'vibrant')."""
        return list(THEMES.keys())
