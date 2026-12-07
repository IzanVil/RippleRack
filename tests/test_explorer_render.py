"""The graph page as one self-contained HTML file.

The page carries its data as JSON that is never markup, says in its own Content-Security-Policy
that only its inline script and style may run, loads nothing from outside, and still lists every
component when JavaScript does not run.
"""

from __future__ import annotations

import base64
import hashlib
import html
import json
import re
import time
from typing import Any

from ripplerack.explorer import to_html
from ripplerack.explorer.data import page_data
from ripplerack.parser import LoadedDatacenter, parse_datacenter
from tests.helpers import load_variant, server_of

HOSTILE = '</script><img src=x onerror=alert(1)> "quoted" ü 🚀'
PROJECT_URL = "https://github.com/IzanVil/RippleRack"
ID_FIELD = {"name": "id", "type": "integer"}


def _one(pattern: str, page: str) -> str:
    found = re.findall(pattern, page, flags=re.DOTALL)
    assert len(found) == 1, pattern
    return str(found[0])


def _embedded(page: str) -> str:
    return _one(r'<script type="application/json" id="page-data">(.*?)</script>', page)


def _program(page: str) -> str:
    return _one(r"<script>(.*?)</script>", page)


def _style(page: str) -> str:
    return _one(r"<style>(.*?)</style>", page)


def _meta_csp(page: str) -> str:
    return _one(r'<meta http-equiv="Content-Security-Policy" content="(.*?)">', page)


def _fallback(page: str) -> str:
    return _one(r'<section id="fallback"[^>]*>(.*?)</section>', page)


def _digest(text: str) -> str:
    return base64.b64encode(hashlib.sha256(text.encode("utf-8")).digest()).decode("ascii")


def _hostile(data: dict[str, Any]) -> None:
    data["name"] = HOSTILE
    server_of(data, "srv-a1")["services"][0]["description"] = HOSTILE


def _large() -> LoadedDatacenter:
    """About 360 components: 10 racks of 5 servers with 4 services each, 10 chains of pipelines."""
    racks = [
        {
            "id": f"rack-{r}",
            "power_capacity_kw": 50,
            "servers": [
                {
                    "id": f"srv-{r}-{s}",
                    "cpu_cores": 64,
                    "memory_gb": 256,
                    "power_kw": 1,
                    "services": [
                        {"id": f"svc-{r}-{s}-{v}", "cpu_cores": 1, "memory_gb": 1} for v in range(4)
                    ],
                }
                for s in range(5)
            ],
        }
        for r in range(10)
    ]
    pipelines = [
        {
            "id": f"p-{i}",
            "runs_on": f"svc-{i % 10}-0-0",
            "schema": {"name": f"s{i}", "version": "1.0.0", "fields": [ID_FIELD]},
            "inputs": [{"pipeline": f"p-{i - 1}"}] if i % 10 else [],
        }
        for i in range(100)
    ]
    return parse_datacenter({"name": "large", "racks": racks, "pipelines": pipelines})


def test_the_page_is_the_same_every_time(mini_dc: LoadedDatacenter) -> None:
    assert to_html(mini_dc) == to_html(mini_dc)


def test_the_embedded_data_reads_back_as_the_page_data(mini_dc: LoadedDatacenter) -> None:
    assert json.loads(_embedded(to_html(mini_dc))) == page_data(mini_dc)


def test_hostile_text_is_never_markup() -> None:
    page = to_html(load_variant(_hostile))
    assert "<img" not in page
    assert page.count("<script") == 2
    assert html.escape(HOSTILE) in page


def test_the_csp_allows_exactly_the_inline_script_and_style(mini_dc: LoadedDatacenter) -> None:
    page = to_html(mini_dc)
    csp = _meta_csp(page)
    assert "default-src 'none'" in csp
    assert f"'sha256-{_digest(_program(page))}'" in csp
    assert f"'sha256-{_digest(_style(page))}'" in csp


def test_the_page_loads_nothing_from_outside(mini_dc: LoadedDatacenter) -> None:
    page = to_html(mini_dc)
    assert set(re.findall(r"https?://[^\s\"'<>)]+", page)) <= {PROJECT_URL}
    assert " src=" not in page
    assert "@import" not in page
    assert "url(" not in page


def test_without_javascript_every_component_is_listed(mini_dc: LoadedDatacenter) -> None:
    fallback = _fallback(to_html(mini_dc))
    assert all(f">{node}<" in fallback for node in mini_dc.graph.nodes)


def test_without_javascript_each_component_reads_as_sentences(mini_dc: LoadedDatacenter) -> None:
    assert (
        "<li><code>kafka</code>. Event broker. Depends on <code>srv-a1</code>. "
        "Used by <code>orders-ingest</code>, <code>spark</code>.</li>"
    ) in _fallback(to_html(mini_dc))


def test_a_description_that_ends_with_a_period_gets_no_second_one() -> None:
    def ends_with_a_period(data: dict[str, Any]) -> None:
        server_of(data, "srv-a1")["services"][0]["description"] = "Primary database."

    fallback = _fallback(to_html(load_variant(ends_with_a_period)))
    assert "Primary database. Depends on" in fallback


def test_a_datacenter_with_one_empty_rack_renders() -> None:
    tiny = parse_datacenter({"name": "tiny", "racks": [{"id": "r", "power_capacity_kw": 1}]})
    assert ">r<" in _fallback(to_html(tiny))


def test_a_large_datacenter_is_rendered_quickly() -> None:
    large = _large()
    started = time.perf_counter()
    page = to_html(large)
    assert time.perf_counter() - started < 2
    assert len(page.encode("utf-8")) < 1_500_000
