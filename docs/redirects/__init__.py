"""Redirects for documentation pages that moved.

The keys are Sphinx docnames relative to ``docs/``. The values are absolute
site paths; ``sphinx-reredirects`` turns them into paths relative to each
redirect page. Keep one entry per moved page so old URLs keep working.
"""

redirects = {
    "authors": "/contributors.html",
    "contributing": "/contributing/index.html",
    "release": "/contributing/release.html",
    "sandbox": "/contributing/sandbox.html",
}
