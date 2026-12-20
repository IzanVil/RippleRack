"""What the two Markdown reports share: the safe syntax and how to fit it in a comment.

The builders in :mod:`ripplerack.markdown.impact` and :mod:`ripplerack.markdown.diff` turn what
the engine found into blocks of lines; this module renders and shortens those blocks, and holds the
words and emoji the two reports share.
"""

from __future__ import annotations

import re
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from typing import TypeVar

from ripplerack.impact import NodeStatus, Severity
from ripplerack.semver import ChangeLevel

DEFAULT_MAX_ITEMS = 25
MAX_CHARACTERS = 60_000  # GitHub refuses a comment of more than 65,536
MAX_VALUE = 200  # a longer text from a file is shortened

SEVERITY_LABELS = {
    Severity.NONE: "⚪ NONE",
    Severity.LOW: "🟢 LOW",
    Severity.MEDIUM: "🟡 MEDIUM",
    Severity.HIGH: "🟠 HIGH",
    Severity.CRITICAL: "🔴 CRITICAL",
}
STATUS_LABELS = {
    NodeStatus.BROKEN: "❌ broken",
    NodeStatus.AT_RISK: "⚠️ at risk",
    NodeStatus.AFFECTED: "affected",
}

_ROOM = 200  # left free for the line that closes a report that had to be cut
_SHORTENED = "_This report was shortened to fit in a comment._"
_CUT = "_… the rest of the report does not fit in a comment._"

# What is left out, attempt after attempt, until the report fits: (diagrams, lists of components).
_ATTEMPTS = ((True, True), (False, True), (False, False))

_T = TypeVar("_T")
Block = list[str]  # lines that go together; an empty line separates two blocks


@dataclass(frozen=True)
class _Style:
    """What a report includes: how many rows a list shows, whether it draws and lists."""

    max_items: int  # 0 shows every row
    diagram: bool
    details: bool

    def shown(self, items: Sequence[_T]) -> list[_T]:
        """The items that are listed."""
        return list(items) if self.max_items <= 0 else list(items[: self.max_items])

    def hidden(self, items: Sequence[object]) -> int:
        """How many items are not listed."""
        return 0 if self.max_items <= 0 else max(0, len(items) - self.max_items)


def _heading(severity: Severity) -> str:
    return f"## RippleRack · {SEVERITY_LABELS[severity]}"


def _level(level: ChangeLevel) -> str:
    return f"**{level}**" if level is ChangeLevel.MAJOR else str(level)


def _fit(build: Callable[[_Style], list[Block]], max_items: int, diagram: bool) -> str:
    """The report that ``build`` writes, shortened until it fits in a comment."""
    text = ""
    for with_diagram, with_details in _ATTEMPTS:
        blocks = build(_Style(max_items, diagram and with_diagram, with_details))
        if (diagram and not with_diagram) or not with_details:
            blocks.append([_SHORTENED])
        text = _render(blocks)
        if len(text) <= MAX_CHARACTERS:
            return text
    return _cut(text)


def _cut(text: str) -> str:
    """The lines of ``text`` that fit, then a line that says the rest was left out."""
    kept: list[str] = []
    size = 0
    for line in text.splitlines():
        size += len(line) + 1
        if size > MAX_CHARACTERS - _ROOM:
            break
        kept.append(line)
    return _render([kept, [_CUT]])


def _render(blocks: list[Block]) -> str:
    return "\n".join(_join(blocks)) + "\n"


def _join(blocks: list[Block]) -> Block:
    """The lines of some blocks, with an empty line between two of them."""
    lines: Block = []
    for block in blocks:
        if lines and block:
            lines.append("")
        lines.extend(block)
    return lines


def _code(text: str, *, cell: bool = False) -> str:
    """``text`` as an inline code span: one line, not too long, safe in a table cell if asked."""
    one_line = " ".join(text.split()) or " "
    if len(one_line) > MAX_VALUE:
        one_line = one_line[: MAX_VALUE - 1].rstrip() + "…"
    if cell:
        one_line = one_line.replace("|", "\\|")
    longest = max((len(run) for run in re.findall(r"`+", one_line)), default=0)
    ticks = "`" * (longest + 1)
    pad = " " if one_line.startswith("`") or one_line.endswith("`") else ""
    return f"{ticks}{pad}{one_line}{pad}{ticks}"


def _fence(text: str, language: str) -> Block:
    """``text`` in a fenced code block that no line of ``text`` can close."""
    longest = max((len(run) for run in re.findall(r"`{3,}", text)), default=0)
    ticks = "`" * max(3, longest + 1)
    return [f"{ticks}{language}", *text.rstrip("\n").split("\n"), ticks]


def _table(
    headers: Sequence[str], rows: Sequence[Sequence[str]], *, right: Sequence[str] = ()
) -> Block:
    divider = ["---:" if header in right else "---" for header in headers]
    return [_row(headers), _row(divider), *(_row(row) for row in rows)]


def _row(cells: Sequence[str]) -> str:
    return "| " + " | ".join(cells) + " |"


def _details(summary: str, blocks: list[Block]) -> Block:
    """A folded section. The empty line after the summary lets GitHub read Markdown inside."""
    return ["<details>", f"<summary>{summary}</summary>", "", *_join(blocks), "", "</details>"]


def _listing(lines: Block, hidden: int) -> list[Block]:
    """A table or a list followed by the note that says how many rows were left out."""
    if not hidden:
        return [lines]
    return [lines, [f"_… and {hidden} more (use --max-items 0 to list all)_"]]


def _names(names: Sequence[str], style: _Style, *, cell: bool) -> str:
    """Some names as code, separated by commas; the ones beyond ``max_items`` are counted."""
    text = ", ".join(_code(name, cell=cell) for name in style.shown(names))
    hidden = style.hidden(names)
    return f"{text}, … {hidden} more" if hidden else text


def _count(number: int, word: str) -> str:
    return f"{number} {word}" if number == 1 else f"{number} {word}s"
