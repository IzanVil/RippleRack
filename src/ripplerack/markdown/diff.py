"""The Markdown report of a comparison between two datacenters.

``diff_to_markdown`` turns a :class:`~ripplerack.diff.DatacenterDiff` into GitHub-flavoured
Markdown. Each schema impact is rendered by the impact report's :func:`_schema_section`.
"""

from __future__ import annotations

import networkx as nx

from ripplerack.describe import PARENT_LABELS, describe_change, diff_counts
from ripplerack.diff import ComponentRef, DatacenterDiff
from ripplerack.markdown.common import (
    DEFAULT_MAX_ITEMS,
    Block,
    _code,
    _details,
    _fit,
    _heading,
    _listing,
    _names,
    _Style,
    _table,
)
from ripplerack.markdown.impact import _schema_section


def diff_to_markdown(
    result: DatacenterDiff,
    graph: nx.DiGraph[str],
    *,
    max_items: int = DEFAULT_MAX_ITEMS,
    diagram: bool = True,
) -> str:
    """What differs between two datacenters, as a Markdown report.

    ``graph`` is the graph of the head datacenter, which is where the impact is measured.
    """
    return _fit(lambda style: _diff_blocks(result, graph, style), max_items, diagram)


def _diff_blocks(result: DatacenterDiff, graph: nx.DiGraph[str], style: _Style) -> list[Block]:
    counts = diff_counts(result)
    blocks = [
        [_heading(result.severity)],
        [f"{_code(result.base_name)} → {_code(result.head_name)} · {counts}"],
    ]
    if result.metadata:
        blocks.append([f"- datacenter {_code(describe_change(c))}" for c in result.metadata])
    for report in result.schema_impacts:
        blocks += _schema_section(report, graph, style)
    blocks += _removed_blocks(result, style)
    blocks += _warning_blocks(result, style)
    blocks += _hint_blocks(result, style)
    if style.details:
        blocks += _component_blocks(result, style)
        blocks += _dependency_blocks(result, style)
    return blocks


def _removed_blocks(result: DatacenterDiff, style: _Style) -> list[Block]:
    items = result.removed_with_dependents
    if not items:
        return []
    rows = [
        [_code(item.id, cell=True), str(item.kind), _names(item.dependents, style, cell=True)]
        for item in style.shown(items)
    ]
    table = _table(["component", "kind", "dependents"], rows)
    return [["**Removed, but still depended on**"], *_listing(table, style.hidden(items))]


def _warning_blocks(result: DatacenterDiff, style: _Style) -> list[Block]:
    if not result.warnings:
        return []
    lines = [f"- ⚠️ {_code(warning.message)}" for warning in style.shown(result.warnings)]
    return [["**Warnings**"], *_listing(lines, style.hidden(result.warnings))]


def _hint_blocks(result: DatacenterDiff, style: _Style) -> list[Block]:
    if not result.possible_renames:
        return []
    lines = [
        f"- {rename.kind} {_code(rename.old)} may have been renamed to {_code(rename.new)}"
        for rename in style.shown(result.possible_renames)
    ]
    return [["**Hints**"], *_listing(lines, style.hidden(result.possible_renames))]


def _component_blocks(result: DatacenterDiff, style: _Style) -> list[Block]:
    """The components that were added, removed and modified, folded."""
    rows = [
        *(_component_row("added", ref) for ref in result.added),
        *(_component_row("removed", ref) for ref in result.removed),
        *(
            [
                "modified",
                str(component.kind),
                _code(component.id, cell=True),
                "<br>".join(
                    _code(describe_change(c, details="above"), cell=True) for c in component.changes
                ),
            ]
            for component in result.modified
        ),
    ]
    if not rows:
        return []
    summary = (
        f"Components: {len(result.added)} added · {len(result.removed)} removed · "
        f"{len(result.modified)} modified"
    )
    table = _table(["change", "kind", "id", "details"], style.shown(rows))
    return [_details(summary, _listing(table, style.hidden(rows)))]


def _component_row(change: str, ref: ComponentRef) -> list[str]:
    where = (
        "" if ref.parent is None else f"{PARENT_LABELS[ref.kind]} {_code(ref.parent, cell=True)}"
    )
    return [change, str(ref.kind), _code(ref.id, cell=True), where]


def _dependency_blocks(result: DatacenterDiff, style: _Style) -> list[Block]:
    """The explicit dependencies that were added, removed and changed, folded."""
    rows = [
        *(
            [word, _code(f"{dep.source} → {dep.target}", cell=True), str(dep.kind)]
            for word, deps in (
                ("added", result.dependencies_added),
                ("removed", result.dependencies_removed),
            )
            for dep in deps
        ),
        *(
            [
                "modified",
                _code(f"{dep.source} → {dep.target}", cell=True),
                f"{dep.before} → {dep.after}",
            ]
            for dep in result.dependencies_modified
        ),
    ]
    if not rows:
        return []
    summary = (
        f"Dependencies: {len(result.dependencies_added)} added · "
        f"{len(result.dependencies_removed)} removed · {len(result.dependencies_modified)} modified"
    )
    table = _table(["change", "dependency", "kind"], style.shown(rows))
    return [_details(summary, _listing(table, style.hidden(rows)))]
