"""Command line interface for RippleRack.

Each command loads what it is given, asks the engine, and hands the result to ``display`` for
people, to ``report`` for the JSON documents or to ``mermaid`` for a diagram.
"""

from __future__ import annotations

from typing import Annotated

import typer

from ripplerack import __version__
from ripplerack.cli.diff import diff
from ripplerack.cli.graph import GraphFormat, graph
from ripplerack.cli.impact import impact
from ripplerack.cli.schema_import import import_command
from ripplerack.cli.simulate import simulate_command
from ripplerack.cli.validate import validate
from ripplerack.display import console

app = typer.Typer(
    name="ripplerack",
    help="Simulate datacenters & data pipelines and measure the ripple effect of every change.",
    no_args_is_help=True,
    add_completion=False,
)


def _version_callback(value: bool) -> None:
    if value:
        console.print(f"ripplerack {__version__}")
        raise typer.Exit()


@app.callback()
def main(
    version: Annotated[
        bool,
        typer.Option("--version", callback=_version_callback, is_eager=True, help="Show version."),
    ] = False,
) -> None:
    """RippleRack: datacenter simulation + data SemVer + impact analysis."""


app.command()(validate)
app.command()(impact)
app.command()(diff)
app.command("import")(import_command)
app.command("simulate")(simulate_command)
app.command()(graph)

__all__ = ["GraphFormat", "app"]
