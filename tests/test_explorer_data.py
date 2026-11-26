"""What the graph page shows: every component with its details, the edges, and what each one drags.

The blast radius of each component is the one ``impact`` and ``simulate`` use, stored as
``[index, distance, parent]`` so the page can rebuild every path without searching the graph.
"""

from __future__ import annotations

from typing import Any

from ripplerack.explorer.data import page_data
from ripplerack.impact import blast_radius
from ripplerack.parser import LoadedDatacenter
from tests.helpers import assert_json_golden


def _node(data: dict[str, Any], node_id: str) -> dict[str, Any]:
    found: dict[str, Any] = next(node for node in data["nodes"] if node["id"] == node_id)
    return found


def _rebuilt(data: dict[str, Any], index: int, ids: list[str]) -> list[tuple[str, int, list[str]]]:
    """The blast radius of ``ids[index]`` as ``(id, distance, path)``, rebuilt from the parents."""
    paths = {index: [ids[index]]}
    rebuilt = []
    for target, distance, parent in data["impact"][index]:
        paths[target] = [*paths[parent], ids[target]]
        rebuilt.append((ids[target], distance, paths[target]))
    return rebuilt


def test_the_page_data_of_the_example_matches_the_golden_file(mini_dc: LoadedDatacenter) -> None:
    assert_json_golden("explorer_mini.json", page_data(mini_dc))


def test_the_impact_of_every_component_is_its_blast_radius(mini_dc: LoadedDatacenter) -> None:
    data = page_data(mini_dc)
    ids = [node["id"] for node in data["nodes"]]
    for index, node_id in enumerate(ids):
        expected = [(a.id, a.distance, a.path) for a in blast_radius(mini_dc.graph, node_id)]
        assert _rebuilt(data, index, ids) == expected, node_id


def test_a_service_says_where_it_runs(mini_dc: LoadedDatacenter) -> None:
    kafka = _node(page_data(mini_dc), "kafka")
    assert kafka["kind"] == "service"
    assert kafka["details"] == {
        "server": "srv-a1",
        "rack": "rack-a",
        "cpuCores": 8,
        "memoryGb": 32,
        "description": "Event broker",
    }


def test_a_pipeline_carries_its_schema_and_inputs(mini_dc: LoadedDatacenter) -> None:
    enriched = _node(page_data(mini_dc), "orders-enriched")["details"]
    assert enriched["runsOn"] == "spark"
    assert [item["pipeline"] for item in enriched["inputs"]] == ["orders-ingest"]
    assert enriched["schema"]["name"]
    assert enriched["schema"]["version"]


def test_edges_carry_their_relation(mini_dc: LoadedDatacenter) -> None:
    data = page_data(mini_dc)
    ids = [node["id"] for node in data["nodes"]]
    assert [ids.index("kafka"), ids.index("orders-ingest"), "runs"] in data["edges"]
