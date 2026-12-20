"""Redirects for documentation pages that moved.

The keys are Sphinx docnames relative to ``docs/``. The values are relative
target paths so redirects keep working when the documentation is hosted under
a path prefix such as ``/en/latest/``. Keep one entry per moved page so old
URLs keep working.
"""

redirects = {
    "authors": "contributors.html",
    "contributing": "contributing/index.html",
    "release": "contributing/release.html",
    "sandbox": "contributing/sandbox.html",
}
