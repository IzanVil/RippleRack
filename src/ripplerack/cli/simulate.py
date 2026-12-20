from __future__ import annotations

from enum import StrEnum
from typing import Annotated

import typer

from ripplerack.cli.common import DatacenterFile, exit_with_error, load_or_fail
from ripplerack.display import print_simulation
from ripplerack.parser import ErrorCode
from ripplerack.report import dumps, simulate_to_dict
from ripplerack.simulate import simulate


class SimulateFormat(StrEnum):
    TEXT = "text"
    JSON = "json"


def simulate_command(
    file: DatacenterFile,
    load: Annotated[
        float,
        typer.Option(
            "--load",
            "-l",
            min=0.0,
            help="Multiplier of the demand of the services and the arrival of the pipelines.",
        ),
    ] = 1.0,
    fail: Annotated[
        list[str] | None,
        typer.Option("--fail", "-f", help="Component id to take down (repeatable)."),
    ] = None,
    output_format: Annotated[
        SimulateFormat,
        typer.Option(
            "--format", "-F", help="Output format: text, or json (documented, versioned)."
        ),
    ] = SimulateFormat.TEXT,
    fail_on_overloaded: Annotated[
        bool,
        typer.Option(
            "--fail-on-overloaded", help="Exit with code 2 if anything is above its capacity."
        ),
    ] = False,
) -> None:
    """Simulate capacity under load and the cascade of component failures."""
    json_mode = output_format is SimulateFormat.JSON
    loaded = load_or_fail(file, command="simulate", json_mode=json_mode)
    try:
        report = simulate(loaded.datacenter, loaded.graph, load_factor=load, failures=fail)
    except KeyError as exc:
        exit_with_error(
            f"unknown component(s): {exc.args[0]}",
            code=ErrorCode.UNKNOWN_COMPONENT,
            command="simulate",
            json_mode=json_mode,
        )
    if json_mode:
        typer.echo(dumps(simulate_to_dict(loaded.datacenter.name, report)), nl=False)
    else:
        print_simulation(report)
    if fail_on_overloaded and report.overloaded:
        raise typer.Exit(code=2)
