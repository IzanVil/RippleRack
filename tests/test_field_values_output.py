"""What each output shows when the values of a field change, whatever the values hold."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pytest
import yaml
from typer.testing import CliRunner

from ripplerack.cli import app
from ripplerack.explorer.data import page_data
from ripplerack.parser import parse_datacenter
from tests.helpers import raw_datacenter

runner = CliRunner()
HOSTILE = "[red]x[/red] :warning: @team `|` \x1b[31m\nnew line"
QUOTED = repr(HOSTILE)


def with_status(values: list[str] | None) -> dict[str, Any]:
    data = raw_datacenter()
    schema = next(p for p in data["pipelines"] if p["id"] == "orders-ingest")["schema"]
    status: dict[str, Any] = {"name": "status", "type": "string"}
    schema["fields"].append(status if values is None else {**status, "values": values})
    return data


@pytest.fixture
def files(tmp_path: Path) -> tuple[str, str]:
    for name, values in (("base", ["new", "paid"]), ("head", ["new", "paid", HOSTILE])):
        text = yaml.safe_dump(with_status(values), allow_unicode=True)
        (tmp_path / f"{name}.yaml").write_text(text, encoding="utf-8")
    return str(tmp_path / "base.yaml"), str(tmp_path / "head.yaml")


def run(*args: str, code: int = 0) -> str:
    result = runner.invoke(app, list(args), env={"COLUMNS": "400"})
    assert result.exit_code == code, result.output
    return result.stdout


def test_a_new_value_closes_the_gate(files: tuple[str, str]) -> None:
    run("diff", *files, "--fail-on-breaking", code=2)
    run("diff", *reversed(files), "--fail-on-breaking")


def test_the_json_says_what_changed_and_lists_the_values(files: tuple[str, str]) -> None:
    document = json.loads(run("diff", *files, "--format", "json"))
    [impact] = document["schemaChanges"]
    [change] = impact["schema"]["changes"]
    assert change == {
        "kind": "values_changed",
        "level": "major",
        "field": "status",
        "message": f"field 'status' may now be {QUOTED}",
        "breaksReaders": True,
    }
    [modified] = document["components"]["modified"]
    [fields] = [c for c in modified["changes"] if c["attribute"] == "schema.fields"]
    assert fields["before"][-1]["values"] == ["new", "paid"]
    assert fields["after"][-1]["values"] == ["new", "paid", HOSTILE]
    assert fields["after"][0]["values"] is None


def test_the_terminal_shows_a_value_as_it_is_and_obeys_nothing_in_it(
    files: tuple[str, str],
) -> None:
    out = run("diff", *files)
    assert out.count(QUOTED) == 2
    assert "\x1b[31m" not in out


def test_the_markdown_report_keeps_a_value_inside_code(files: tuple[str, str]) -> None:
    out = run("diff", *files, "--format", "markdown")
    lines = [line for line in out.splitlines() if "@team" in line]
    assert lines
    for line in lines:
        assert "<code>" in line or "``" in line


def test_the_page_lists_the_values_of_a_field() -> None:
    nodes = page_data(parse_datacenter(with_status(["new", HOSTILE])))["nodes"]
    pipeline = next(node for node in nodes if node["id"] == "orders-ingest")
    fields = pipeline["details"]["schema"]["fields"]
    assert fields[-1]["values"] == ["new", HOSTILE]
    assert fields[0]["values"] is None
