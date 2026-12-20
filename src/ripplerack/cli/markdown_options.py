from __future__ import annotations

from typing import Annotated

import typer

from ripplerack.markdown import DEFAULT_MAX_ITEMS

MaxItems = Annotated[
    int | None,
    typer.Option(
        "--max-items",
        min=0,
        help="Markdown: how many rows a table or list shows before it says how many more "
        f"there are (default {DEFAULT_MAX_ITEMS}; 0 shows all).",
        show_default=False,
    ),
]
Diagram = Annotated[
    bool | None,
    typer.Option(
        "--diagram/--no-diagram",
        help="Markdown: draw the diagram of the impact (default: draw it).",
        show_default=False,
    ),
]


def markdown_options(
    *, markdown: bool, max_items: int | None, diagram: bool | None
) -> tuple[int, bool]:
    """The ``--max-items`` and ``--diagram`` of a Markdown report, with their defaults.

    They shape a Markdown report, so asking for them with another format is a usage error.
    """
    if not markdown:
        for given, option in ((max_items, "--max-items"), (diagram, "--diagram/--no-diagram")):
            if given is not None:
                raise typer.BadParameter(
                    "it only applies to --format markdown", param_hint=f"'{option}'"
                )
    return (
        DEFAULT_MAX_ITEMS if max_items is None else max_items,
        True if diagram is None else diagram,
    )
