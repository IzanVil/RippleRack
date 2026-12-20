"""Markdown reports to paste in the comment of a pull request.

``impact_to_markdown`` and ``diff_to_markdown`` turn what the engine found into GitHub-flavoured
Markdown. Like the Mermaid diagram it is meant to be read by people, so it has no envelope and its
wording may change; see ``docs/output-formats.md``.

A comment is not a terminal, so three things are taken care of here:

* Everything that comes from a file is written as code. A datacenter can be called ``@team`` or
  ``</details>``; as code it mentions nobody and cannot open or close anything. A table cell escapes
  its ``|``, and a code span or a fence is one backtick longer than any run of them inside.
* GitHub refuses a comment of more than 65,536 characters. Each list shows ``max_items`` rows; a
  report that is still too long loses its diagrams, then its lists of components and dependencies,
  and is cut at a line as a last resort.
* The diagram draws what the change reaches and the racks and servers that host it, not the whole
  datacenter, which can be much larger than what a reviewer needs to see.

The impact report lives in :mod:`ripplerack.markdown.impact` and the comparison in
:mod:`ripplerack.markdown.diff`; what they share (the safe Markdown syntax and how a report is
fitted into a comment) lives in :mod:`ripplerack.markdown.common`.
"""

from __future__ import annotations

from ripplerack.markdown.common import (
    DEFAULT_MAX_ITEMS,
    MAX_CHARACTERS,
    MAX_VALUE,
    SEVERITY_LABELS,
    STATUS_LABELS,
)
from ripplerack.markdown.diff import diff_to_markdown
from ripplerack.markdown.impact import impact_to_markdown

__all__ = [
    "DEFAULT_MAX_ITEMS",
    "MAX_CHARACTERS",
    "MAX_VALUE",
    "SEVERITY_LABELS",
    "STATUS_LABELS",
    "diff_to_markdown",
    "impact_to_markdown",
]
