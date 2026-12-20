"""The Markdown report of the impact of one schema change.

``impact_to_markdown`` turns an :class:`~ripplerack.impact.ImpactReport` into GitHub-flavoured
Markdown. The comparison in :mod:`ripplerack.markdown.diff` reuses :func:`_schema_section` to render
each schema impact it compares.
"""

from __future__ import annotations

from collections.abc import Iterator

import networkx as nx

from ripplerack.impact import ImpactReport, NodeStatus
from ripplerack.markdown.common import (
    DEFAULT_MAX_ITEMS,
    SEVERITY_LABELS,
    STATUS_LABELS,
    Block,
    _code,
    _count,
    _details,
    _fence,
    _fit,
    _heading,
    _level,
    _listing,
    _names,
    _Style,
    _table,
)
from ripplerack.mermaid import MermaidHighlight, to_mermaid
from ripplerack.semver import SchemaDiff

_NO_BREAKS = "✅ No consumer breaks."


def impact_to_markdown(
    datacenter_name: str,
    report: ImpactReport,
    graph: nx.DiGraph[str],
    *,
    max_items: int = DEFAULT_MAX_ITEMS,
    diagram: bool = True,
) -> str:
    """The impact of a schema change on a pipeline, as a Markdown report."""
    return _fit(
        lambda style: _impact_blocks(datacenter_name, report, graph, style), max_items, diagram
    )


def _impact_blocks(
    name: str, report: ImpactReport, graph: nx.DiGraph[str], style: _Style
) -> list[Block]:
    blocks = [[_heading(report.severity)]]
    if not report.diff.changes:
        return [*blocks, [f"No schema changes detected in {_code(report.pipeline)}."]]
    blocks.append([_impact_line(name, report)])
    blocks += _schema_blocks(report.diff, style)
    blocks += _consumer_blocks(report, style)
    blocks += _downstream_blocks(report, graph, style)
    return blocks


def _impact_line(name: str, report: ImpactReport) -> str:
    """What the change reaches, and how much of it breaks or is at risk."""
    sentence = (
        f"Changing {_code(report.pipeline)} in {_code(name)} reaches "
        f"{_count(len(report.affected), 'component')}"
    )
    counts = [
        f"{STATUS_LABELS[status]} {number}"
        for status, number in (
            (NodeStatus.BROKEN, len(report.broken_consumers)),
            (NodeStatus.AT_RISK, len(report.at_risk)),
        )
        if number
    ]
    return f"{sentence}: {' · '.join(counts)}" if counts else f"{sentence}."


def _schema_section(report: ImpactReport, graph: nx.DiGraph[str], style: _Style) -> list[Block]:
    """The schema change of one pipeline, inside a comparison of two datacenters."""
    blocks = [[f"### {SEVERITY_LABELS[report.severity]} · {_code(report.pipeline)}"]]
    blocks += _schema_blocks(report.diff, style)
    blocks += _consumer_blocks(report, style)
    if report.broken_consumers:
        blocks += _diagram_blocks(graph, report, style, collapsed=True)
    return blocks


def _schema_blocks(diff: SchemaDiff, style: _Style) -> list[Block]:
    """The line that says which versions, the warning about the version, the changes."""
    old, new = diff.old, diff.new
    blocks = [
        [
            f"Schema {_code(old.name)} {_code(old.version)} → {_code(new.version)} · "
            f"change: {_level(diff.level)} · suggested version {_code(diff.suggested_version)}"
        ]
    ]
    if not diff.version_is_consistent:
        blocks.append(
            [
                f"⚠️ The declared version {_code(new.version)} is too low for a "
                f"{diff.level} change (expected ≥ {_code(diff.suggested_version)})."
            ]
        )
    changes = sorted(diff.changes, key=lambda change: change.level, reverse=True)
    rows = [
        [_level(c.level), _code(str(c.kind)), _code(c.message, cell=True)]
        for c in style.shown(changes)
    ]
    table = _table(["level", "kind", "detail"], rows)
    return [*blocks, ["**Schema changes**"], *_listing(table, style.hidden(changes))]


def _consumer_blocks(report: ImpactReport, style: _Style) -> list[Block]:
    """The consumers that break and what is at risk; or the news that nothing breaks."""
    if not report.broken_consumers:
        return [[_NO_BREAKS]]
    consumers = sorted(report.broken_consumers, key=lambda consumer: consumer.pipeline)
    rows = [
        [
            _code(consumer.pipeline, cell=True),
            _names(consumer.fields, style, cell=True) or "-",
            _code("; ".join(change.message for change in consumer.changes), cell=True),
        ]
        for consumer in style.shown(consumers)
    ]
    table = _table(["pipeline", "fields", "reason"], rows)
    blocks = [["**Broken consumers**"], *_listing(table, style.hidden(consumers))]
    if report.at_risk:
        at_risk = _names(report.at_risk, style, cell=False)
        blocks.append([f"At risk ({len(report.at_risk)}): {at_risk}"])
    return blocks


def _downstream_blocks(report: ImpactReport, graph: nx.DiGraph[str], style: _Style) -> list[Block]:
    """What the change reaches, and the diagram; open when something breaks, else folded."""
    if not report.affected:
        return []
    statuses = report.statuses()
    rows = [
        [
            STATUS_LABELS[statuses[node.id]],
            _code(node.id, cell=True),
            node.kind,
            str(node.distance),
            _code(" → ".join(node.path), cell=True),
        ]
        for node in style.shown(report.affected)
    ]
    table = _table(["status", "component", "kind", "hops", "path"], rows, right=["hops"])
    listing = _listing(table, style.hidden(report.affected))
    if report.broken_consumers:
        return [["**Downstream components**"], *listing, *_diagram_blocks(graph, report, style)]
    summary = f"Downstream components ({len(report.affected)})"
    return [_details(summary, listing), *_diagram_blocks(graph, report, style, collapsed=True)]


def _diagram_blocks(
    graph: nx.DiGraph[str], report: ImpactReport, style: _Style, *, collapsed: bool = False
) -> list[Block]:
    """The diagram of what the change reaches; none if it is off, a note if it is too large."""
    if not style.diagram:
        return []
    if style.hidden(report.affected):
        reached = _count(len(report.affected), "component")
        return [
            [f"_Diagram left out: the change reaches {reached} (use --max-items 0 to draw it)._"]
        ]
    zone = _induced(graph, _impact_nodes(graph, report))
    drawing = _fence(to_mermaid(zone, MermaidHighlight.from_impact(report)), "mermaid")
    if collapsed:
        return [_details("Diagram of the impact", [drawing])]
    return [["**Diagram of the impact**"], drawing]


def _impact_nodes(graph: nx.DiGraph[str], report: ImpactReport) -> set[str]:
    """The pipeline that changes, what it reaches and the racks and servers that host all that."""
    reached = {report.pipeline, *(node.id for node in report.affected)}
    return reached | {host for node in reached for host in _hosts(graph, node)}


def _hosts(graph: nx.DiGraph[str], node: str) -> Iterator[str]:
    """The server and the rack that a node hangs from, closest first."""
    current = node
    while True:
        host = next(
            (
                upstream
                for upstream in graph.predecessors(current)
                if graph.edges[upstream, current].get("relation") == "hosts"
            ),
            None,
        )
        if host is None:
            return
        yield host
        current = host


def _induced(graph: nx.DiGraph[str], keep: set[str]) -> nx.DiGraph[str]:
    """``graph`` reduced to the nodes in ``keep``, in the order the graph has them.

    ``DiGraph.subgraph`` may walk a set of nodes, and the order of a set of texts changes from one
    run to the next; a diagram that is written in that order would not be the same twice.
    """
    zone: nx.DiGraph[str] = nx.DiGraph(name=graph.graph.get("name", ""))
    for node, data in graph.nodes(data=True):
        if node in keep:
            zone.add_node(node, **data)
    for upstream, downstream, data in graph.edges(data=True):
        if upstream in keep and downstream in keep:
            zone.add_edge(upstream, downstream, **data)
    return zone
