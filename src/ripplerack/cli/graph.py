from __future__ import annotations

from collections.abc import Callable
from enum import StrEnum
from pathlib import Path
from typing import Annotated

import networkx as nx
import typer
from rich.markup import escape

from ripplerack.cli.common import DatacenterFile, exit_with_error, load_or_fail, write_text
from ripplerack.display import console, err_console, render_tree
from ripplerack.explorer import to_html
from ripplerack.graph import to_dot, to_json
from ripplerack.mermaid import to_mermaid
from ripplerack.parser import LoadedDatacenter, RippleRackError


class GraphFormat(StrEnum):
    TREE = "tree"
    DOT = "dot"
    JSON = "json"
    MERMAID = "mermaid"
    HTML = "html"


def _from_graph(export: Callable[[nx.DiGraph[str]], str]) -> Callable[[LoadedDatacenter], str]:
    """An exporter that only needs the graph, given the whole loaded datacenter."""
    return lambda loaded: export(loaded.graph)


# How each format that is not the tree turns the datacenter into text.
GRAPH_EXPORTERS: dict[GraphFormat, Callable[[LoadedDatacenter], str]] = {
    GraphFormat.DOT: _from_graph(to_dot),
    GraphFormat.JSON: _from_graph(to_json),
    GraphFormat.MERMAID: _from_graph(to_mermaid),
    GraphFormat.HTML: to_html,
}


def graph(
    file: DatacenterFile,
    output_format: Annotated[
        GraphFormat, typer.Option("--format", "-F", help="Output format.")
    ] = GraphFormat.TREE,
    output: Annotated[
        Path | None, typer.Option("--output", "-o", help="Write to a file instead of stdout.")
    ] = None,
) -> None:
    """Show or export the dependency graph."""
    loaded = load_or_fail(file, command="graph")
    if output_format is GraphFormat.TREE:
        if output is not None:
            err_console.print(
                "[bold red]error:[/] --output requires --format dot, json, mermaid or html"
            )
            raise typer.Exit(code=1)
        console.print(render_tree(loaded))
        return

    text = GRAPH_EXPORTERS[output_format](loaded)
    if output is None:
        typer.echo(text, nl=False)
        return
    try:
        write_text(output, text)
    except RippleRackError as exc:
        exit_with_error(str(exc), code=exc.code, command="graph")
    console.print(f"[green]✓[/] graph written to {escape(str(output))}")
