"""The values that ``enum`` and ``const`` allow.

A field lists them when they are all text or all whole numbers, like the field. Any others, such
as decimals or a mixture, are written in a note at the end of its description.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Any

from ripplerack.importers.common import child, one_line
from ripplerack.importers.json_schema.problems import invalid

MAX_NOTED_VALUES = 10


@dataclass(frozen=True)
class Allowed:
    """The values a schema allows, and the words that introduce them in a note."""

    values: list[Any]
    label: str


def allowed_by(flat: dict[str, Any], pointer: str) -> Allowed | None:
    """The values ``enum`` or ``const`` allows; none if the schema lists no value."""
    if "enum" in flat:
        values = flat["enum"]
        if not isinstance(values, list):
            raise invalid(child(pointer, "enum"), "enum must be a list")
        return Allowed(values, "One of") if values else None
    if "const" in flat:
        return Allowed([flat["const"]], "Always")
    return None


def note_of(allowed: Allowed) -> str:
    """``One of: a, b, c``: the values, as far as a description can hold them."""
    unique: dict[str, str] = {}
    for value in allowed.values:
        if value is not None:
            unique.setdefault(json.dumps(value, sort_keys=True), _shown(value))
    if not unique:
        return ""
    text = ", ".join(list(unique.values())[:MAX_NOTED_VALUES])
    if len(unique) > MAX_NOTED_VALUES:
        text += f", … ({len(unique)} values)"
    return f"{allowed.label}: {text}"


def with_note(description: str, note: str) -> str:
    """``description`` followed by ``note`` as another sentence."""
    if not note:
        return description
    if not description:
        return note
    separator = " " if description.endswith((".", "!", "?")) else ". "
    return f"{description}{separator}{note}"


def _shown(value: Any) -> str:
    if isinstance(value, str) and value.strip():
        return one_line(value)
    return json.dumps(value, ensure_ascii=False)
