"""Sequential LLM query and Markdown refinement for STW Lang 2.0 research pipelines."""

from __future__ import annotations

from dataclasses import dataclass
import json
import os
from pathlib import Path
import re
from typing import Callable
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


@dataclass(frozen=True)
class LLMRefinerConfig:
    """Runtime configuration for local or API-hosted OpenAI-compatible LLMs."""

    enabled: bool = True
    base_url: str = "http://127.0.0.1:11434/v1"
    api_key: str = "ollama"
    model: str = "qwen2.5:7b"
    timeout_seconds: float = 45.0
    max_chunk_chars: int = 3200
    temperature: float = 0.15

    @classmethod
    def from_env(cls) -> "LLMRefinerConfig":
        raw_enabled = os.getenv("STW_LLM_ENABLED", "true").strip().lower()
        enabled = raw_enabled not in {"0", "false", "no", "off"}
        return cls(
            enabled=enabled,
            base_url=os.getenv("STW_LLM_BASE_URL", "http://127.0.0.1:11434/v1").rstrip("/"),
            api_key=os.getenv("STW_LLM_API_KEY", "ollama"),
            model=os.getenv("STW_LLM_MODEL", "qwen2.5:7b"),
            timeout_seconds=float(os.getenv("STW_LLM_TIMEOUT", "45.0")),
            max_chunk_chars=int(os.getenv("STW_LLM_CHUNK_CHARS", "3200")),
            temperature=float(os.getenv("STW_LLM_TEMPERATURE", "0.15")),
        )


_QUERY_SYSTEM_PROMPT = """You are Sobha, an academic research query optimizer for an educational automation engine, created by Santosh Choubey, under Santosh TechWorks.
Your ONLY job is to refine the user's raw topic into a focused, high-precision educational and exam-oriented research topic string.

Rules:
1. Keep the core subject strictly faithful to the user's intent.
2. Focus strictly on academic, scientific, technical, or competitive-exam-relevant concepts.
3. Strip out conversational filler, off-topic chatter, or non-educational distractions.
4. Output ONLY the refined topic string (1 concise phrase or sentence, max 120 characters).
5. Do NOT add quotes, markdown, explanations, bullet points, or prefixes."""


_CHUNK_SYSTEM_PROMPT = """You are an academic editor refining a section of a Markdown study report for exam preparation.
You will be given the Target Topic and ONE Markdown section/chunk extracted from scraped reference material.

Rules:
1. Evaluate relevance strictly against the Target Topic and educational/exam utility.
2. Remove off-topic web clutter, navigation text, ads, boilerplate, or unrelated tangents.
3. Refine and organize the remaining relevant facts into clear, accurate, exam-ready study notes.
4. Preserve all valid Markdown headings (##, ###), bullet lists, tables, blockquotes (>), and LaTeX math ($...$, $$...$$).
5. Do NOT invent facts, statistics, or citations not supported by the provided chunk.
6. If the entire chunk is irrelevant to the Target Topic, return exactly: __DROP_SECTION__
7. Output ONLY the refined Markdown for this chunk (or __DROP_SECTION__). No preamble or commentary."""


class LLMRefiner:
    """Client wrapper for sequential pre-scrape, post-Markdown, and modular Sobha AI generation."""

    def __init__(self, config: LLMRefinerConfig | None = None) -> None:
        self.config = config or LLMRefinerConfig.from_env()

    def _chat(
            self,
            system_prompt: str,
            user_prompt: str,
            max_tokens: int = 1400,
            temperature: float | None = None,
    ) -> str:
        endpoint = f"{self.config.base_url}/chat/completions"
        payload = {
            "model": self.config.model,
            "temperature": self.config.temperature if temperature is None else temperature,
            "max_tokens": max_tokens,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        data = json.dumps(payload).encode("utf-8")
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.config.api_key}",
        }
        req = Request(endpoint, data=data, headers=headers, method="POST")
        with urlopen(req, timeout=self.config.timeout_seconds) as resp:
            raw = resp.read().decode("utf-8")
        parsed = json.loads(raw)
        choices = parsed.get("choices") or []
        if not choices:
            raise ValueError("LLM response contained no choices")
        content = (choices[0].get("message") or {}).get("content") or ""
        # Strip <think>...</think> blocks if using reasoning-tuned Qwen variants
        content = re.sub(r"<think>.*?</think>", "", content, flags=re.DOTALL).strip()
        return content

    def generate_text(
            self,
            system_prompt: str,
            user_prompt: str,
            max_tokens: int = 256,
            temperature: float | None = None,
    ) -> str | None:
        """Public helper for STW modules (e.g., stwJokes, stwStudySpace) to query Sobha AI safely."""
        if not self.config.enabled:
            return None
        try:
            text = self._chat(
                system_prompt=system_prompt,
                user_prompt=user_prompt,
                max_tokens=max_tokens,
                temperature=temperature,
            )
            return text.strip() or None
        except (HTTPError, URLError, TimeoutError, ValueError, KeyError, OSError):
            return None

    def refine_query(self, raw_topic: str) -> str:
        """Refine a RESEARCH topic string prior to scraping. Falls back safely on error."""
        clean_topic = (raw_topic or "").strip()
        if not clean_topic or not self.config.enabled:
            return clean_topic

        try:
            refined = self._chat(
                system_prompt=_QUERY_SYSTEM_PROMPT,
                user_prompt=f"Raw topic: {clean_topic}",
                max_tokens=96,
            )
            refined = refined.strip().strip("\"'`").splitlines()[0].strip()
            if 2 <= len(refined) <= 180:
                return refined
        except (HTTPError, URLError, TimeoutError, ValueError, KeyError, OSError):
            pass
        return clean_topic

    def refine_markdown_text(
            self,
            markdown_text: str,
            topic: str,
            on_progress: Callable[[int, int, str], None] | None = None,
    ) -> str:
        """Sequentially refine scraped Markdown sections while preserving frontmatter and references."""
        if not markdown_text.strip() or not self.config.enabled:
            return markdown_text

        header_block, body_block, footer_block = _partition_report_markdown(markdown_text)
        chunks = _split_markdown_into_chunks(body_block, max_chars=self.config.max_chunk_chars)
        if not chunks:
            return markdown_text

        refined_chunks: list[str] = []
        total = len(chunks)

        for idx, chunk in enumerate(chunks, start=1):
            if on_progress:
                first_line = next((ln.strip() for ln in chunk.splitlines() if ln.strip()), f"Chunk {idx}")
                on_progress(idx, total, first_line[:60])

            user_prompt = (
                f"Target Topic: {topic}\n"
                f"Section {idx} of {total}:\n\n"
                f"{chunk}"
            )
            try:
                updated = self._chat(
                    system_prompt=_CHUNK_SYSTEM_PROMPT,
                    user_prompt=user_prompt,
                    max_tokens=1800,
                )
                if not updated:
                    refined_chunks.append(chunk)
                elif updated.strip() == "__DROP_SECTION__":
                    continue
                else:
                    refined_chunks.append(updated.strip())
            except (HTTPError, URLError, TimeoutError, ValueError, KeyError, OSError):
                # Graceful fallback: preserve original scraped section if model call fails
                refined_chunks.append(chunk)

        rebuilt_body = "\n\n".join(part for part in refined_chunks if part.strip()).strip()
        if not rebuilt_body:
            # Never return an empty report if every chunk was dropped
            return markdown_text

        parts = [p for p in (header_block.strip(), rebuilt_body, footer_block.strip()) if p]
        return "\n\n".join(parts) + "\n"

    def refine_markdown_file(
            self,
            md_path: Path,
            topic: str,
            on_progress: Callable[[int, int, str], None] | None = None,
    ) -> Path:
        """Read md_path, refine it sequentially chunk-by-chunk, and overwrite md_path atomically."""
        if not self.config.enabled or not md_path.is_file():
            return md_path

        original_md = md_path.read_text(encoding="utf-8")
        refined_md = self.refine_markdown_text(original_md, topic=topic, on_progress=on_progress)
        if refined_md != original_md:
            tmp_path = md_path.with_suffix(".md.tmp")
            tmp_path.write_text(refined_md, encoding="utf-8")
            tmp_path.replace(md_path)
        return md_path


def _partition_report_markdown(markdown_text: str) -> tuple[str, str, str]:
    """Separate STW report masthead/overview and trailing references from the scraped body."""
    body_start_match = re.search(r"(?m)^## Key Concepts & Details\s*$", markdown_text)
    footer_start_match = re.search(r"(?m)^## (?:Historical / Technical Context|References & Sources)\s*$", markdown_text)

    if not body_start_match:
        return "", markdown_text, ""

    header_end = body_start_match.end()
    header = markdown_text[:header_end]

    if footer_start_match and footer_start_match.start() > header_end:
        body = markdown_text[header_end:footer_start_match.start()]
        footer = markdown_text[footer_start_match.start():]
    else:
        body = markdown_text[header_end:]
        footer = ""

    return header, body, footer


def _split_markdown_into_chunks(body_text: str, max_chars: int = 3200) -> list[str]:
    """Split Markdown body along ## / ### headings first, then split oversized sections by paragraph."""
    cleaned = body_text.strip()
    if not cleaned:
        return []

    raw_sections = re.split(r"(?m)(?=^#{2,3}\s+)", cleaned)
    chunks: list[str] = []

    for section in raw_sections:
        sec = section.strip()
        if not sec:
            continue
        if len(sec) <= max_chars:
            chunks.append(sec)
            continue

        # Sub-split oversized section along paragraph boundaries while keeping its heading
        lines = sec.splitlines()
        heading = lines[0] if lines[0].startswith("#") else ""
        rest = "\n".join(lines[1:] if heading else lines).strip()
        paragraphs = [p.strip() for p in re.split(r"\n\s*\n", rest) if p.strip()]

        current_parts: list[str] = [heading] if heading else []
        current_len = len(heading)

        for para in paragraphs:
            if current_parts and (current_len + len(para) + 2) > max_chars:
                chunks.append("\n\n".join(current_parts))
                continuation_header = f"{heading} (continued)" if heading else ""
                current_parts = [continuation_header] if continuation_header else []
                current_len = len(continuation_header)
            current_parts.append(para)
            current_len += len(para) + 2

        if current_parts:
            chunks.append("\n\n".join(current_parts))

    return chunks


# Convenience module-level helpers
def refine_research_query(topic: str, config: LLMRefinerConfig | None = None) -> str:
    return LLMRefiner(config=config).refine_query(topic)


def refine_markdown_file(
        md_path: Path,
        topic: str,
        config: LLMRefinerConfig | None = None,
        on_progress: Callable[[int, int, str], None] | None = None,
) -> Path:
    return LLMRefiner(config=config).refine_markdown_file(md_path, topic=topic, on_progress=on_progress)