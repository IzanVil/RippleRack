"""Where each component of the graph page goes: a layer for how deep it sits, a row inside it.

The layer of a component is the longest chain of dependencies above it, so every edge points to a
later layer. The rows are untangled so that edges between neighbouring layers cross as little as a
few passes manage, and the same graph always gets the same placement.
"""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path

import networkx as nx

from ripplerack.explorer.layout import Placement, place
from ripplerack.parser import LoadedDatacenter, load_datacenter

EXAMPLE_LAYERS = {
    "rack-a": 0,
    "rack-b": 0,
    "srv-a1": 1,
    "srv-a2": 1,
    "srv-b1": 1,
    "postgres": 2,
    "kafka": 2,
    "spark": 3,
    "orders-ingest": 3,
    "orders-enriched": 4,
    "customer-360": 4,
    "revenue-daily": 5,
    "api": 5,
    "dashboard": 6,
}


def test_the_example_is_placed_in_layers_by_longest_path(mini_dc: LoadedDatacenter) -> None:
    assert {node: spot.layer for node, spot in place(mini_dc.graph).items()} == EXAMPLE_LAYERS


def test_every_edge_points_to_a_later_layer(mini_dc: LoadedDatacenter) -> None:
    placed = place(mini_dc.graph)
    edges = mini_dc.graph.edges
    assert all(placed[source].layer < placed[target].layer for source, target in edges)


def test_rows_number_each_layer_from_zero(mini_dc: LoadedDatacenter) -> None:
    rows: dict[int, list[int]] = defaultdict(list)
    for spot in place(mini_dc.graph).values():
        rows[spot.layer].append(spot.row)
    assert all(sorted(found) == list(range(len(found))) for found in rows.values())


def test_the_placement_is_the_same_every_time(examples_dir: Path) -> None:
    first = place(load_datacenter(examples_dir / "mini_datacenter.yaml").graph)
    second = place(load_datacenter(examples_dir / "mini_datacenter.yaml").graph)
    assert list(first.items()) == list(second.items())


def test_rows_follow_the_neighbours_so_edges_do_not_cross() -> None:
    graph: nx.DiGraph[str] = nx.DiGraph()
    graph.add_nodes_from(["a", "b", "c", "d"])
    graph.add_edges_from([("a", "d"), ("b", "c")])
    spot = place(graph)
    assert (spot["a"].row - spot["b"].row) * (spot["d"].row - spot["c"].row) > 0


def test_a_component_with_no_edges_is_in_the_first_layer() -> None:
    graph: nx.DiGraph[str] = nx.DiGraph()
    graph.add_node("lonely")
    assert place(graph) == {"lonely": Placement(layer=0, row=0)}
