"""Everything the graph page shows, gathered once in Python so the page only has to draw it.

Components are referred to by their position in ``nodes`` (the order of the graph), so edges are
``[source, target, relation]`` and the blast radius of each component is a list of
``[index, distance, parent]``: ``parent`` is the component before it on its path, which is enough to
rebuild every path exactly as :func:`~ripplerack.impact.blast_radius` gives it. Keys are camelCase,
like every other JSON document RippleRack writes.
"""

from __future__ import annotations

from typing import Any

import networkx as nx

from ripplerack import __version__
from ripplerack.explorer.layout import Placement, place
from ripplerack.impact import blast_radius
from ripplerack.models import Datacenter, Pipeline, Rack, Server, Service
from ripplerack.parser import LoadedDatacenter
from ripplerack.report import TOOL_NAME


def page_data(loaded: LoadedDatacenter) -> dict[str, Any]:
    """The data of the graph page of ``loaded``."""
    graph = loaded.graph
    index = {node: position for position, node in enumerate(graph.nodes)}
    return {
        "tool": {"name": TOOL_NAME, "version": __version__},
        "datacenter": {
            "name": loaded.datacenter.name,
            "description": loaded.datacenter.description,
        },
        "nodes": _nodes(graph, place(graph), _details(loaded.datacenter)),
        "edges": _edges(graph, index),
        "impact": [_impact(graph, node, index) for node in graph.nodes],
    }


def _nodes(
    graph: nx.DiGraph[str], placed: dict[str, Placement], details: dict[str, dict[str, Any]]
) -> list[dict[str, Any]]:
    return [
        {
            "id": node,
            "kind": str(graph.nodes[node]["kind"]),
            "layer": spot.layer,
            "row": spot.row,
            "details": details[node],
        }
        for node, spot in placed.items()
    ]


def _edges(graph: nx.DiGraph[str], index: dict[str, int]) -> list[list[Any]]:
    return [
        [index[source], index[target], str(data["relation"])]
        for source, target, data in graph.edges(data=True)
    ]


def _impact(graph: nx.DiGraph[str], node: str, index: dict[str, int]) -> list[list[int]]:
    """The blast radius of ``node`` as ``[index, distance, parent]``, closest first."""
    return [
        [index[affected.id], affected.distance, index[affected.path[-2]]]
        for affected in blast_radius(graph, node)
    ]


def _details(datacenter: Datacenter) -> dict[str, dict[str, Any]]:
    """What the panel says about each component, by id."""
    details: dict[str, dict[str, Any]] = {}
    for rack in datacenter.racks:
        details[rack.id] = _rack_details(rack)
        for server in rack.servers:
            details[server.id] = _server_details(rack, server)
            for service in server.services:
                details[service.id] = _service_details(rack, server, service)
    for pipeline in datacenter.pipelines:
        details[pipeline.id] = _pipeline_details(pipeline)
    return details


def _rack_details(rack: Rack) -> dict[str, Any]:
    return {"powerCapacityKw": rack.power_capacity_kw}


def _server_details(rack: Rack, server: Server) -> dict[str, Any]:
    return {
        "rack": rack.id,
        "cpuCores": server.cpu_cores,
        "memoryGb": server.memory_gb,
        "powerKw": server.power_kw,
    }


def _service_details(rack: Rack, server: Server, service: Service) -> dict[str, Any]:
    return {
        "server": server.id,
        "rack": rack.id,
        "cpuCores": service.cpu_cores,
        "memoryGb": service.memory_gb,
        "description": service.description,
    }


def _pipeline_details(pipeline: Pipeline) -> dict[str, Any]:
    schema = pipeline.schema_
    return {
        "runsOn": pipeline.runs_on,
        "schema": {
            "name": schema.name,
            "version": schema.version,
            "fields": [
                {
                    "name": field.name,
                    "type": str(field.type),
                    "values": field.values,
                    "nullable": field.nullable,
                    "description": field.description,
                }
                for field in schema.fields
            ],
        },
        "inputs": [{"pipeline": item.pipeline, "fields": item.fields} for item in pipeline.inputs],
        "flow": {
            "arrival": pipeline.arrival,
            "throughput": pipeline.throughput,
            "latency": pipeline.latency,
            "outputRatio": pipeline.output_ratio,
        },
    }
