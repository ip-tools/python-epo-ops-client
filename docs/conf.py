# Configuration file for the Sphinx documentation builder.
#
# For the full list of built-in configuration values, see the documentation:
# https://www.sphinx-doc.org/en/master/usage/configuration.html

import sys
from pathlib import Path

# Redirects for moved pages. The mapping lives in its own module to keep this
# configuration file focused.
sys.path.insert(0, str(Path(__file__).parent))
from redirects import redirects as redirects  # noqa: E402

# -- Project information -----------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#project-information

project = "python-epo-ops-client"
copyright = "2015-2026, The python-epo-ops-client developers"  # noqa: A001
author = "The python-epo-ops-client developers"

# -- General configuration ---------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#general-configuration

extensions = [
    "autodoc2",
    "myst_parser",
    "sphinx_copybutton",
    "sphinx_design",
    "sphinx_llm.txt",
    "sphinx_reredirects",
    "sphinx_sitemap",
    "sphinxext.opengraph",
]

exclude_patterns = ["_build", "Thumbs.db", ".DS_Store"]
suppress_warnings = [
    "myst.header",
]

# -- Options for HTML output -------------------------------------------------
# https://www.sphinx-doc.org/en/master/usage/configuration.html#options-for-html-output

# Where the documentation is published to. Needed for sphinx-sitemap.
html_baseurl = "https://python-epo-ops-client.readthedocs.io/"

# The theme to use for HTML and HTML Help pages.  See the documentation for
# a list of builtin themes.
#
html_theme = "furo"

# Theme options are theme-specific and customize the look and feel of a theme
# further.  For a list of options available for each theme, see the
# documentation.

html_title = "python-epo-ops-client"

html_theme_options = {
    "sidebar_hide_name": False,
    "source_repository": "https://github.com/ip-tools/python-epo-ops-client/",
    "source_branch": "main",
    "source_directory": "docs/",
    # https://github.com/pradyunsg/furo/blob/main/src/furo/assets/styles/variables/_colors.scss
}

# Add any paths that contain custom static files (such as style sheets) here,
# relative to this directory. They are copied after the builtin static files,
# so a file named "default.css" will overwrite the builtin "default.css".
html_static_path = ["_static"]

# Custom styling for the documentation theme.
html_css_files = ["custom.css"]

# Custom sidebar templates, must be a dictionary that maps document names
# to template names.
#
# The default sidebars (for documents that don't match any pattern) are
# defined by theme itself.  Builtin themes are using these templates by
# default: ``['localtoc.html', 'relations.html', 'sourcelink.html',
# 'searchbox.html']``.
#
# html_sidebars = {}

html_show_sourcelink = True


# -- Link checking -------------------------------------------------------

linkcheck_ignore = [
    # EPO developer portal rejects automated link checks with HTTP 403.
    r"https://developers\.epo\.org/user/register",
    r"https://developers\.epo\.org/ops-v3-2/apis",
]
linkcheck_anchors_ignore_for_url = []

# Retry a link a few times before declaring it broken.
linkcheck_retries = 3


# -- Extension configuration -------------------------------------------------

# Configure sphinx-autodoc2
autodoc2_packages = [
    "../epo_ops",
]
autodoc2_output_dir = "apidocs"
autodoc2_render_plugin = "myst"
autodoc2_docstring_parser_regexes = [
    (r".*", "myst"),
]
autodoc2_hidden_objects = ["undoc", "dunder", "private", "inherited"]

# Configure sphinx-copybutton
copybutton_remove_prompts = True
copybutton_line_continuation_character = "\\"
copybutton_prompt_text = (
    r">>> |\.\.\. |\$ |sh\$ |PS> |In \[\d*\]: | {2,5}\.\.\.: | {5,8}: "
)
copybutton_prompt_is_regexp = True

# Configure sphinx-llm.
llms_txt_full_build = True
llms_txt_build_parallel = True

# The Markdown builder preserves these node types as source text. Suppress its
# warnings because documentation builds treat warnings as errors.
llms_txt_suppress_unknown_node_warnings = [
    "meta",
    "PassthroughTextElement",
]

# Configure sphinxext-opengraph
ogp_site_url = "https://python-epo-ops-client.readthedocs.io/"
ogp_enable_meta_description = True

# Configure sphinx-sitemap
sitemap_url_scheme = "{link}"
sitemap_excludes = [
    "search.html",
    "genindex.html",
]

# -- Options for MyST -------------------------------------------------

myst_heading_anchors = 3
myst_enable_extensions = [
    "attrs_block",
    "attrs_inline",
    "colon_fence",
    "deflist",
    "fieldlist",
    "html_admonition",
    "html_image",
    "linkify",
    "replacements",
    "strikethrough",
    "substitution",
    "tasklist",
]
myst_substitutions = {}
myst_html_meta = {
    "google-site-verification": "kDH2Ws762oLwf5V3l-fGrYR9-lgLF6S_Bpd4Dairh7A",
}
