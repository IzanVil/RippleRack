from __future__ import annotations

from pathlib import Path
from typing import Annotated

import typer
from rich.markup import escape

from ripplerack.cli.common import exit_with_error, write_text
from ripplerack.display import console
from ripplerack.importers import (
    DIALECTABLE,
    IMPORTERS,
    SELECTABLE,
    STDIN,
    ImportResult,
    SourceFormat,
    is_identifier,
    is_version,
    read_text,
    render_schema_yaml,
    source_label,
    sql_dialects,
)
from ripplerack.parser import ErrorCode, RippleRackError


def _check_schema_name(value: str | None) -> str | None:
    if value is not None and not is_identifier(value):
        raise typer.BadParameter("use only letters, digits, '_', '.' and '-'")
    return value


def _check_schema_version(value: str) -> str:
    if not is_version(value):
        raise typer.BadParameter("expected MAJOR.MINOR.PATCH, for example 1.0.0")
    return value


def _check_select(select: str | None, source_format: SourceFormat) -> None:
    """``--select`` chooses among the schemas of a file, so it needs a format that has several."""
    if select is not None and source_format not in SELECTABLE:
        raise typer.BadParameter(
            f"a {source_format.value} file describes one schema, so there is nothing to select",
            param_hint="'--select'",
        )


def _check_dialect(dialect: str | None, source_format: SourceFormat) -> str | None:
    """``--dialect`` names the flavour of a SQL file; it is lower case and one that exists."""
    if dialect is None:
        return None
    if source_format not in DIALECTABLE:
        raise typer.BadParameter(
            f"a {source_format.value} file is not SQL, so it has no dialect",
            param_hint="'--dialect'",
        )
    name = dialect.lower()
    if name not in sql_dialects():
        raise typer.BadParameter(
            f"unknown dialect {dialect!r}; the dialects are {', '.join(sql_dialects())}",
            param_hint="'--dialect'",
        )
    return name


def _check_output(output: Path, source: Path, *, force: bool) -> None:
    """Refuse to overwrite the input, or any existing file unless ``--force`` is given."""
    if source != STDIN and output.resolve() == source.resolve():
        raise RippleRackError(
            f"refusing to overwrite the input file {output}", ErrorCode.OUTPUT_EXISTS
        )
    if output.exists() and not force:
        raise RippleRackError(
            f"{output} already exists; use --force to overwrite it", ErrorCode.OUTPUT_EXISTS
        )


def _report_import(result: ImportResult, text: str, target: Path | None) -> None:
    """The warnings on standard error, then the schema on standard output or a summary line."""
    for issue in result.issues:
        typer.secho(str(issue), err=True, fg=typer.colors.YELLOW)
    if target is None:
        typer.echo(text, nl=False)
        return
    schema = result.schema
    console.print(
        f"[green]✓[/] schema [bold]{escape(schema.name)}[/] {schema.version} "
        f"({len(schema.fields)} fields) written to {escape(str(target))}"
    )


def import_command(
    file: Annotated[
        Path,
        typer.Argument(
            help="File to import; - reads standard input.",
            allow_dash=True,
            dir_okay=False,
            show_default=False,
        ),
    ],
    source_format: Annotated[
        SourceFormat, typer.Option("--from", help="Format of FILE.", show_default=False)
    ],
    output: Annotated[
        Path | None,
        typer.Option(
            "--output",
            "-o",
            allow_dash=True,
            dir_okay=False,
            help="Write the schema to this file instead of standard output (- is standard output).",
        ),
    ] = None,
    name: Annotated[
        str | None,
        typer.Option(
            "--name",
            callback=_check_schema_name,
            help="Name of the schema. Default: the title or $id of a JSON Schema, the name "
            "of an Avro record, then the file name.",
            show_default=False,
        ),
    ] = None,
    version: Annotated[
        str,
        typer.Option(
            "--version",
            callback=_check_schema_version,
            help="Version to give the schema; the source has none.",
        ),
    ] = "1.0.0",
    select: Annotated[
        str | None,
        typer.Option(
            "--select",
            help="The record (Avro) or the table (SQL) to import when the file defines several, "
            "by name or full name.",
            show_default=False,
        ),
    ] = None,
    dialect: Annotated[
        str | None,
        typer.Option(
            "--dialect",
            help="SQL: the flavour the file is written in, such as postgres, mysql or sqlite. "
            "Without it the standard syntax is assumed.",
            show_default=False,
        ),
    ] = None,
    lenient: Annotated[
        bool,
        typer.Option(
            "--lenient",
            help="Import what has no equivalent as json fields, with a warning, "
            "instead of failing.",
        ),
    ] = False,
    force: Annotated[
        bool, typer.Option("--force", help="Overwrite the output file if it exists.")
    ] = False,
) -> None:
    """Import a schema from another format and write it as RippleRack YAML.

    The result is a schema file: `impact --schema` reads it as is, and under a pipeline's
    `schema:` key it describes what the pipeline produces. Warnings go to standard error.
    """
    _check_select(select, source_format)
    dialect = _check_dialect(dialect, source_format)
    target = None if output is None or output == STDIN else output
    try:
        if target is not None:
            _check_output(target, file, force=force)
        result = IMPORTERS[source_format](
            read_text(file),
            source=source_label(file),
            name=name,
            version=version,
            lenient=lenient,
            select=select,
            dialect=dialect,
        )
        text = render_schema_yaml(result.schema)
        if target is not None:
            write_text(target, text)
    except RippleRackError as exc:
        exit_with_error(str(exc), code=exc.code, command="import")
    _report_import(result, text, target)
