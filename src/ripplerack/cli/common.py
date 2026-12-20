from __future__ import annotations

from pathlib import Path
from typing import Annotated, NoReturn

import typer
from rich.markup import escape

from ripplerack.display import err_console
from ripplerack.parser import ErrorCode, LoadedDatacenter, RippleRackError, load_datacenter
from ripplerack.report import dumps, error_to_dict

DatacenterFile = Annotated[
    Path, typer.Argument(help="Datacenter YAML file.", dir_okay=False, show_default=False)
]


def exit_with_error(
    message: str, *, code: ErrorCode, command: str, json_mode: bool = False
) -> NoReturn:
    """Report an error and exit with status 1.

    In JSON mode the error is a JSON document on stderr (stdout stays empty);
    otherwise it is a human-readable line. The message is escaped so that text
    that looks like Rich markup, such as ``[abc]`` in a path, is printed verbatim.
    """
    if json_mode:
        typer.echo(dumps(error_to_dict(command, code, message)), err=True, nl=False)
    else:
        err_console.print(f"[bold red]error:[/] {escape(message)}")
    raise typer.Exit(code=1)


def load_or_fail(path: Path, *, command: str, json_mode: bool = False) -> LoadedDatacenter:
    try:
        return load_datacenter(path)
    except RippleRackError as exc:
        exit_with_error(str(exc), code=exc.code, command=command, json_mode=json_mode)


def write_text(target: Path, text: str) -> None:
    """Write ``text`` to ``target``; a file that cannot be written is a ``RippleRackError``."""
    try:
        target.write_text(text, encoding="utf-8")
    except OSError as exc:
        raise RippleRackError(f"cannot write {target}: {exc}", ErrorCode.IO_ERROR) from exc
