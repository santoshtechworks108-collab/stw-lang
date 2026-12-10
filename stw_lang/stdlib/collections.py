"""Standard Library - Collections and Data Structures for STW Lang 2.0."""

from __future__ import annotations

from typing import Any


def filter_list(items: list[Any], predicate: Any) -> list[Any]:
    """Filter list items matching predicate."""
    if callable(predicate):
        return [item for item in items if predicate(item)]
    return [item for item in items if item == predicate]


def map_list(items: list[Any], mapper: Any) -> list[Any]:
    """Apply mapper function to list items."""
    if callable(mapper):
        return [mapper(item) for item in items]
    return items


def unique_items(items: list[Any]) -> list[Any]:
    """Return list with deduplicated items preserving order."""
    seen = set()
    result = []
    for item in items:
        if item not in seen:
            seen.add(item)
            result.append(item)
    return result
