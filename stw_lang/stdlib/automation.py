"""Standard Library - Automation workflow helpers for STW Lang 2.0."""

from __future__ import annotations

import time
from typing import Callable, Any

from stw_lang.errors import STWError


def sleep_seconds(seconds: float) -> None:
    """Pause execution for specified duration in seconds."""
    time.sleep(seconds)


def retry_operation(
    action: Callable[[], Any],
    max_attempts: int = 3,
    delay: float = 1.0,
    backoff: float = 2.0,
) -> Any:
    """Retry an operation with exponential backoff."""
    attempt = 0
    current_delay = delay
    last_error: Exception | None = None

    while attempt < max_attempts:
        try:
            return action()
        except Exception as exc:
            last_error = exc
            attempt += 1
            if attempt < max_attempts:
                time.sleep(current_delay)
                current_delay *= backoff

    raise STWError(f"Operation failed after {max_attempts} attempts: {last_error}") from last_error
