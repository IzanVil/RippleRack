"""The graph as a page to explore: ``ripplerack graph FILE --format html``.

The modules go one way, each with one job: ``layout`` places the components, ``data`` gathers
what the page shows, ``render`` writes the self-contained HTML, and ``assets`` holds the page
itself, which only draws and responds: everything it shows is computed here, in Python.
"""

from ripplerack.explorer.render import to_html

__all__ = ["to_html"]
