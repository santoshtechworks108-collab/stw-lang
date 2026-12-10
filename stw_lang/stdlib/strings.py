"""Standard Library - String manipulation for STW Lang 2.0."""

from __future__ import annotations

import re


def capitalize_words(text: str) -> str:
    """Capitalize each word in text."""
    return " ".join(word.capitalize() for word in text.split())


def slugify(text: str) -> str:
    """Convert string to clean URL/filename slug."""
    value = re.sub(r"[^\w.-]+", "_", text.strip(), flags=re.UNICODE).strip("._")
    value = re.sub(r"_+", "_", value[:80]).strip("._")
    return value or "slug"


def truncate_text(text: str, length: int = 100, suffix: str = "...") -> str:
    """Truncate text to given length with suffix."""
    if len(text) <= length:
        return text
    return text[: max(0, length - len(suffix))].rstrip() + suffix
