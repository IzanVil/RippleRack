"""Where each component goes on the page: a layer for how deep it sits, a row inside the layer.

The layer of a component is the longest chain of dependencies above it, so every edge points to a
later layer: a service that depends on another service, or a pipeline that feeds a service, still
draws left to right. The rows start in the order of the file and are then untangled with a few
barycenter passes, which move each component next to the ones it is connected to. Ties keep the
current order and then the id, so the same graph always gets the same placement.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass

import networkx as nx

# Each sweep goes down the layers and back up; four are enough for the graphs a datacenter makes.
SWEEPS = 4


@dataclass(frozen=True)
class Placement:
    """The column (``layer``) and the position inside it (``row``) of one component."""

    layer: int
    row: int


def place(graph: nx.DiGraph[str]) -> dict[str, Placement]:
    """The placement of every component of ``graph``, in the order of its nodes."""
    columns = _columns(graph, _layers(graph))
    _untangle(graph, columns)
    spots = {
        node: Placement(layer, row)
        for layer, column in enumerate(columns)
        for row, node in enumerate(column)
    }
    return {node: spots[node] for node in graph.nodes}


def _layers(graph: nx.DiGraph[str]) -> dict[str, int]:
    """For each component, the length of the longest chain of dependencies above it."""
    layers: dict[str, int] = {}
    for node in nx.topological_sort(graph):
        layers[node] = max((layers[above] + 1 for above in graph.predecessors(node)), default=0)
    return layers


def _columns(graph: nx.DiGraph[str], layers: dict[str, int]) -> list[list[str]]:
    """One list per layer with its components, in the order of the file."""
    columns: list[list[str]] = [[] for _ in range(max(layers.values(), default=-1) + 1)]
    for node in graph.nodes:
        columns[layers[node]].append(node)
    return columns


def _untangle(graph: nx.DiGraph[str], columns: list[list[str]]) -> None:
    """Reorder each layer so that components sit next to the ones they are connected to."""
    for _ in range(SWEEPS):
        for column in columns[1:]:
            _reorder(column, graph.predecessors, columns)
        for column in reversed(columns[:-1]):
            _reorder(column, graph.successors, columns)


def _reorder(
    column: list[str],
    neighbours: Callable[[str], Iterable[str]],
    columns: list[list[str]],
) -> None:
    """Sort ``column`` by the mean row of each component's ``neighbours`` (barycenter)."""
    rows = {node: row for other in columns for row, node in enumerate(other)}

    def key(node: str) -> tuple[float, int, str]:
        around = [rows[other] for other in neighbours(node)]
        centre = sum(around) / len(around) if around else rows[node]
        return (centre, rows[node], node)

    column.sort(key=key)
