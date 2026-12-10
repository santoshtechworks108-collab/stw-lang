"""Standard Library - Math utilities for STW Lang 2.0."""

from __future__ import annotations

import math
from typing import Sequence


def clamp(value: float, min_val: float, max_val: float) -> float:
    """Clamp value between min and max bounds."""
    return max(min_val, min(value, max_val))


def average(numbers: Sequence[float]) -> float:
    """Compute arithmetic mean of sequence."""
    if not numbers:
        return 0.0
    return sum(numbers) / len(numbers)


def round_to(value: float, decimals: int = 2) -> float:
    """Round value to specified decimal places."""
    return round(value, decimals)
