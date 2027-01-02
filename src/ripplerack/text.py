"""How a message quotes what comes from a file."""

from __future__ import annotations

from collections.abc import Sequence

_LISTED = 10


def listing(items: Sequence[str | int]) -> str:
    """The first few items, quoted, and how many there are if that is not all of them."""
    text = ", ".join(repr(item) for item in items[:_LISTED])
    return f"{text}, … ({len(items)} in all)" if len(items) > _LISTED else text
