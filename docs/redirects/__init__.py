"""Redirects for documentation pages that moved.

The keys are Sphinx docnames relative to ``docs/``. The values are target paths
relative to each source page URL so redirects keep working when the
documentation is hosted under a path prefix such as ``/en/latest/``. Keep one
entry per moved page so old URLs keep working.
"""

redirects = {
    "authors": "contributors.html",
    "concept/middlewares": "../concept/middleware.html",
    "contributing": "contribute/index.html",
    "release": "contribute/release.html",
    "sandbox": "contribute/sandbox.html",
    "tutorials/examples": "../example/index.html",
    "tutorials/index": "../example/index.html",
}
