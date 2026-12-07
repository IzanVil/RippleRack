"""The README and ``docs/output-formats.md`` must show the HTML page of the graph.

Every format of ``graph`` has its example line in the README, the guide has a section for the
page and links to it from its introduction, and the roadmap no longer promises what is done.
"""

from __future__ import annotations

from pathlib import Path

from ripplerack.cli import GraphFormat

ROOT = Path(__file__).resolve().parent.parent
README = (ROOT / "README.md").read_text(encoding="utf-8")
GUIDE = (ROOT / "docs" / "output-formats.md").read_text(encoding="utf-8")


def test_the_readme_shows_every_format_of_graph() -> None:
    for fmt in GraphFormat:
        if fmt is not GraphFormat.TREE:
            assert f"-F {fmt.value}" in README, fmt


def test_the_guide_has_a_section_for_the_page_and_links_to_it() -> None:
    lines = GUIDE.splitlines()
    assert "## HTML page" in lines
    assert lines.index("## HTML page") < lines.index("## Mermaid")
    introduction = GUIDE[: GUIDE.index("## Conventions")]
    assert "(#html-page)" in introduction


def test_the_roadmap_no_longer_promises_the_web_page() -> None:
    assert "Web UI to explore the graph" not in README
