from __future__ import annotations

from enum import StrEnum
from pathlib import Path
from typing import Annotated

import typer

from ripplerack.cli.common import load_or_fail
from ripplerack.cli.markdown_options import Diagram, MaxItems, markdown_options
from ripplerack.diff import diff_datacenters
from ripplerack.display import print_diff
from ripplerack.markdown import diff_to_markdown
from ripplerack.report import diff_to_dict, dumps


class DiffFormat(StrEnum):
    TEXT = "text"
    JSON = "json"
    MARKDOWN = "markdown"


def diff(
    base: Annotated[
        Path,
        typer.Argument(help="Base datacenter file (before).", dir_okay=False, show_default=False),
    ],
    head: Annotated[
        Path,
        typer.Argument(help="Head datacenter file (after).", dir_okay=False, show_default=False),
    ],
    output_format: Annotated[
        DiffFormat,
        typer.Option(
            "--format",
            "-F",
            help="Output format: text, json (documented and versioned) or a markdown report "
            "for a pull request.",
        ),
    ] = DiffFormat.TEXT,
    fail_on_breaking: Annotated[
        bool,
        typer.Option("--fail-on-breaking", help="Exit with code 2 if any consumer breaks."),
    ] = False,
    max_items: MaxItems = None,
    diagram: Diagram = None,
) -> None:
    """Compare two datacenter files: components, schemas and cascading impact."""
    json_mode = output_format is DiffFormat.JSON
    rows, draw = markdown_options(
        markdown=output_format is DiffFormat.MARKDOWN, max_items=max_items, diagram=diagram
    )
    base_loaded = load_or_fail(base, command="diff", json_mode=json_mode)
    head_loaded = load_or_fail(head, command="diff", json_mode=json_mode)
    result = diff_datacenters(base_loaded, head_loaded)

    if json_mode:
        typer.echo(dumps(diff_to_dict(result)), nl=False)
    elif output_format is DiffFormat.MARKDOWN:
        typer.echo(
            diff_to_markdown(result, head_loaded.graph, max_items=rows, diagram=draw), nl=False
        )
    else:
        print_diff(result, base, head)
    if fail_on_breaking and result.broken_consumers:
        raise typer.Exit(code=2)
