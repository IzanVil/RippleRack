"""The graph page as one self-contained HTML file.

The template, the style and the program live in ``assets/`` and travel inside the package. The
data goes in a ``<script type="application/json">`` with ``<``, ``>`` and ``&`` escaped, so no
text of the YAML can close it; the version for readers without JavaScript is written here with
every text escaped; and the page's own Content-Security-Policy allows only its inline script and
style, by their hash, and nothing from outside.
"""

from __future__ import annotations

import base64
import hashlib
import html
import json
from importlib import resources
from string import Template
from typing import Any

from ripplerack.explorer.data import page_data
from ripplerack.graph import NodeKind
from ripplerack.parser import LoadedDatacenter

# The files of ``assets/js/``, in the order they are joined into the one program of the page.
JS_FILES: tuple[str, ...] = ("model.js", "graph.js", "panel.js", "controls.js", "app.js")

PROJECT_URL = "https://github.com/IzanVil/RippleRack"

# How the page names each kind of component, in the order the fallback lists them.
KIND_TITLES = {
    NodeKind.RACK: "Racks",
    NodeKind.SERVER: "Servers",
    NodeKind.SERVICE: "Services",
    NodeKind.PIPELINE: "Pipelines",
}

# Inside a JSON string these are the same characters, and none of them can end the script.
_SCRIPT_SAFE = str.maketrans({"<": "\\u003c", ">": "\\u003e", "&": "\\u0026"})


def to_html(loaded: LoadedDatacenter) -> str:
    """The graph page of ``loaded``."""
    return render_page(page_data(loaded))


def render_page(data: dict[str, Any]) -> str:
    """Fill the template with ``data``, the style, the program and the fallback."""
    program = _program()
    style = _asset("page.css")
    return Template(_asset("page.html")).substitute(
        title=html.escape(data["datacenter"]["name"]),
        csp=_csp(program, style),
        style=style,
        data=embed_json(data),
        fallback=fallback_html(data),
        program=program,
        version=html.escape(data["tool"]["version"]),
        project=PROJECT_URL,
    )


def embed_json(data: dict[str, Any]) -> str:
    """``data`` as compact JSON that is safe inside a ``<script>`` element."""
    text = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(",", ":"))
    return text.translate(_SCRIPT_SAFE)


def fallback_html(data: dict[str, Any]) -> str:
    """Every component as text, by kind, with what it depends on and what uses it directly."""
    ids = [node["id"] for node in data["nodes"]]
    depends_on: list[list[str]] = [[] for _ in ids]
    used_by: list[list[str]] = [[] for _ in ids]
    for source, target, _relation in data["edges"]:
        depends_on[target].append(ids[source])
        used_by[source].append(ids[target])
    groups = []
    for kind, title in KIND_TITLES.items():
        items = [
            _fallback_item(node, depends_on[index], used_by[index])
            for index, node in enumerate(data["nodes"])
            if node["kind"] == kind
        ]
        if items:
            groups.append(f"<h3>{title}</h3>\n<ul>\n" + "\n".join(items) + "\n</ul>")
    return "\n".join(groups)


def _fallback_item(node: dict[str, Any], depends_on: list[str], used_by: list[str]) -> str:
    """One component as short sentences: its id, its description and its direct neighbours."""
    parts = [f"<code>{html.escape(node['id'])}</code>"]
    description = (node["details"].get("description") or "").rstrip(".")
    if description:
        parts.append(html.escape(description))
    if depends_on:
        parts.append("Depends on " + _code_list(depends_on))
    if used_by:
        parts.append("Used by " + _code_list(used_by))
    return "<li>" + ". ".join(parts) + ".</li>"


def _code_list(ids: list[str]) -> str:
    return ", ".join(f"<code>{html.escape(node)}</code>" for node in ids)


def _program() -> str:
    """The files of ``JS_FILES`` joined into one strict function that runs once."""
    body = "\n".join(_asset("js", name) for name in JS_FILES)
    return f'(() => {{\n"use strict";\n{body}}})();\n'


def _csp(program: str, style: str) -> str:
    """A policy that allows the inline program and style of the page and nothing else."""
    return "; ".join(
        [
            "default-src 'none'",
            f"script-src '{_sha256(program)}'",
            f"style-src '{_sha256(style)}'",
            "base-uri 'none'",
            "form-action 'none'",
        ]
    )


def _sha256(text: str) -> str:
    digest = hashlib.sha256(text.encode("utf-8")).digest()
    return "sha256-" + base64.b64encode(digest).decode("ascii")


def _asset(*parts: str) -> str:
    """A file of ``assets/``, read from inside the installed package."""
    resource = resources.files("ripplerack.explorer") / "assets"
    for part in parts:
        resource = resource / part
    return resource.read_text(encoding="utf-8")
