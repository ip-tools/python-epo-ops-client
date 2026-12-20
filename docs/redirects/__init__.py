"""Redirects for documentation pages that moved.

The keys are Sphinx docnames relative to ``docs/``. The values are relative
target paths so redirects keep working when the documentation is hosted under
a path prefix such as ``/en/latest/``. Keep one entry per moved page so old
URLs keep working.
"""

redirects = {
    "authors": "contributors.html",
    "contributing": "contribute/index.html",
    "release": "contribute/release.html",
    "sandbox": "contribute/sandbox.html",
}
