from __future__ import annotations

from enum import StrEnum
from pathlib import Path
from typing import Annotated

import typer

from ripplerack.cli.common import DatacenterFile, exit_with_error, load_or_fail
from ripplerack.cli.markdown_options import Diagram, MaxItems, markdown_options
from ripplerack.display import print_impact
from ripplerack.impact import ImpactReport, analyze_schema_change
from ripplerack.markdown import impact_to_markdown
from ripplerack.mermaid import MermaidHighlight, to_mermaid
from ripplerack.parser import ErrorCode, LoadedDatacenter, RippleRackError, load_schema
from ripplerack.report import dumps, impact_to_dict


class ImpactFormat(StrEnum):
    TEXT = "text"
    JSON = "json"
    MERMAID = "mermaid"
    MARKDOWN = "markdown"


def _impact_report(
    loaded: LoadedDatacenter, pipeline: str, schema: Path, *, json_mode: bool
) -> ImpactReport:
    """The impact of the schema in the file ``schema`` on ``pipeline``; a failure ends the run."""
    try:
        new_schema = load_schema(schema)
        return analyze_schema_change(loaded.datacenter, loaded.graph, pipeline, new_schema)
    except RippleRackError as exc:
        exit_with_error(str(exc), code=exc.code, command="impact", json_mode=json_mode)
    except KeyError:
        exit_with_error(
            f"unknown pipeline '{pipeline}'",
            code=ErrorCode.UNKNOWN_PIPELINE,
            command="impact",
            json_mode=json_mode,
        )


def impact(
    file: DatacenterFile,
    pipeline: Annotated[
        str, typer.Option("--pipeline", "-p", help="Pipeline whose schema changes.")
    ],
    schema: Annotated[
        Path, typer.Option("--schema", "-s", help="YAML file with the new schema.", dir_okay=False)
    ],
    output_format: Annotated[
        ImpactFormat,
        typer.Option(
            "--format",
            "-F",
            help="Output format: text, json (documented, versioned), a mermaid diagram "
            "of the graph with the impact highlighted, or a markdown report for a pull request.",
        ),
    ] = ImpactFormat.TEXT,
    fail_on_breaking: Annotated[
        bool,
        typer.Option("--fail-on-breaking", help="Exit with code 2 if any consumer breaks."),
    ] = False,
    max_items: MaxItems = None,
    diagram: Diagram = None,
) -> None:
    """Compute the cascading impact of a schema change on a pipeline."""
    json_mode = output_format is ImpactFormat.JSON
    rows, draw = markdown_options(
        markdown=output_format is ImpactFormat.MARKDOWN, max_items=max_items, diagram=diagram
    )
    loaded = load_or_fail(file, command="impact", json_mode=json_mode)
    report = _impact_report(loaded, pipeline, schema, json_mode=json_mode)
    if json_mode:
        typer.echo(dumps(impact_to_dict(loaded.datacenter.name, report)), nl=False)
    elif output_format is ImpactFormat.MERMAID:
        highlight = MermaidHighlight.from_impact(report)
        typer.echo(to_mermaid(loaded.graph, highlight), nl=False)
    elif output_format is ImpactFormat.MARKDOWN:
        text = impact_to_markdown(
            loaded.datacenter.name, report, loaded.graph, max_items=rows, diagram=draw
        )
        typer.echo(text, nl=False)
    else:
        print_impact(report)
    if fail_on_breaking and report.broken_consumers:
        raise typer.Exit(code=2)
