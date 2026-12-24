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

html_title = "EPO OPS Client"

html_theme_options = {
    "sidebar_hide_name": False,
    "light_logo": "brand/python-epo-ops-client-mark.svg",
    "dark_logo": "brand/python-epo-ops-client-mark-dark.svg",
    "source_repository": "https://github.com/ip-tools/python-epo-ops-client/",
    "source_branch": "main",
    "source_directory": "docs/",
    # "EPO Azure and Amber": crisp European-blue surfaces with warm amber
    # accents, plus a deep navy dark mode. See Furo's colour variables at
    # https://github.com/pradyunsg/furo/blob/main/src/furo/assets/styles/variables/_colors.scss
    "light_css_variables": {
        "color-brand-primary": "#1A5FA8",
        "color-brand-content": "#17579C",
        "color-brand-visited": "#6B469E",
        "color-foreground-primary": "#0B1B33",
        "color-foreground-secondary": "#3F5068",
        "color-foreground-muted": "#5A6C84",
        "color-foreground-border": "#899DB7",
        "color-background-primary": "#FFFFFF",
        "color-background-secondary": "#F4F8FD",
        "color-background-hover": "#E8F1FB",
        "color-background-hover--transparent": "#E8F1FB00",
        "color-background-border": "#D8E4F1",
        "color-background-item": "#B9CCE0",
        "color-announcement-background": "#081426EE",
        "color-announcement-text": "#EDF4FF",
        "color-api-background": "transparent",
        "color-api-background-hover": "#E8F1FB",
        "color-api-overall": "#5A6C84",
        "color-api-name": "#17579C",
        "color-api-pre-name": "#8A5A00",
        "color-api-paren": "#5A6C84",
        "color-api-keyword": "#0B1B33",
        "color-highlight-on-target": "#FFF1B8",
        "color-inline-code-background": "#EDF3FB",
        "color-highlighted-background": "#D6E7FA",
        "color-highlighted-text": "#0B1B33",
        "color-guilabel-background": "#E1EDFA80",
        "color-guilabel-border": "#C5D7E880",
        "color-guilabel-text": "#0B1B33",
        "color-admonition-background": "transparent",
        "color-admonition-title--note": "#1A72B8",
        "color-admonition-title-background--note": "#1A72B833",
        "color-sidebar-background": "#F4F8FD",
        "color-sidebar-background-border": "#D8E4F1",
        "color-sidebar-brand-text": "#0B1B33",
        "color-sidebar-caption-text": "#5A6C84",
        "color-sidebar-link-text": "#3F5068",
        "color-sidebar-link-text--top-level": "#17579C",
        "color-sidebar-item-background": "#F4F8FD",
        "color-sidebar-item-background--current": "#E1ECF9",
        "color-sidebar-search-text": "#0B1B33",
        "color-sidebar-search-background": "#FFFFFF",
        "color-sidebar-search-background--focus": "#FFFFFF",
        "color-sidebar-search-border": "#C5D7E8",
        "color-sidebar-search-icon": "#5A6C84",
        "color-toc-background": "#FFFFFF",
        "color-toc-title-text": "#5A6C84",
        "color-toc-item-text": "#3F5068",
        "color-toc-item-text--hover": "#0B1B33",
        "color-toc-item-text--active": "#1A5FA8",
        "color-content-foreground": "#0B1B33",
        "color-header-background": "#FFFFFF",
        "color-header-border": "#D8E4F1",
        "color-header-text": "#0B1B33",
        "color-table-header-background": "#EDF3FB",
        "color-table-border": "#D8E4F1",
        "color-card-border": "#C9DBEC",
        "color-card-marginals-background": "#F4F8FD",
        "font-stack--headings": '"Helvetica Neue", "Segoe UI", Arial, sans-serif',
        "font-stack--monospace": '"SFMono-Regular", "Cascadia Code", "Roboto Mono", Menlo, monospace',
    },
    "dark_css_variables": {
        "color-brand-primary": "#74B3FF",
        "color-brand-content": "#93C5FD",
        "color-brand-visited": "#C4B5FD",
        "color-foreground-primary": "#DCE8F7",
        "color-foreground-secondary": "#A6B9D1",
        "color-foreground-muted": "#8096B3",
        "color-foreground-border": "#4D6480",
        "color-background-primary": "#0C1624",
        "color-background-secondary": "#111F33",
        "color-background-hover": "#1A2C46",
        "color-background-hover--transparent": "#1A2C4600",
        "color-background-border": "#243854",
        "color-background-item": "#3A4F6B",
        "color-announcement-background": "#08111EEE",
        "color-announcement-text": "#E6F0FD",
        "color-api-background": "transparent",
        "color-api-background-hover": "#1A2C46",
        "color-api-overall": "#A6B9D1",
        "color-api-name": "#93C5FD",
        "color-api-pre-name": "#F4C95D",
        "color-api-paren": "#A6B9D1",
        "color-api-keyword": "#DCE8F7",
        "color-highlight-on-target": "#40320A",
        "color-inline-code-background": "#111F33",
        "color-highlighted-background": "#1D4E89",
        "color-highlighted-text": "#EAF2FF",
        "color-guilabel-background": "#1D4E8980",
        "color-guilabel-border": "#3B82F680",
        "color-guilabel-text": "#EAF2FF",
        "color-admonition-background": "#0F1B2D",
        "color-admonition-title--note": "#93C5FD",
        "color-admonition-title-background--note": "#93C5FD33",
        "color-sidebar-background": "#111F33",
        "color-sidebar-background-border": "#243854",
        "color-sidebar-brand-text": "#F1F6FD",
        "color-sidebar-caption-text": "#8096B3",
        "color-sidebar-link-text": "#B4C7DE",
        "color-sidebar-link-text--top-level": "#93C5FD",
        "color-sidebar-item-background": "#111F33",
        "color-sidebar-item-background--current": "#1D304C",
        "color-sidebar-search-text": "#F1F6FD",
        "color-sidebar-search-background": "#0C1624",
        "color-sidebar-search-background--focus": "#0C1624",
        "color-sidebar-search-border": "#30496A",
        "color-sidebar-search-icon": "#8096B3",
        "color-toc-background": "#0C1624",
        "color-toc-title-text": "#8096B3",
        "color-toc-item-text": "#A6B9D1",
        "color-toc-item-text--hover": "#F1F6FD",
        "color-toc-item-text--active": "#93C5FD",
        "color-content-foreground": "#DCE8F7",
        "color-header-background": "#0C1624",
        "color-header-border": "#243854",
        "color-header-text": "#F1F6FD",
        "color-table-header-background": "#111F33",
        "color-table-border": "#243854",
        "color-card-border": "#243854",
        "color-card-background": "#111F33",
        "color-card-marginals-background": "#1A2C46",
    },
}

# Syntax highlighting styles matching the light and dark palettes.
pygments_style = "github-light"
pygments_dark_style = "github-dark"

# Add any paths that contain custom static files (such as style sheets) here,
# relative to this directory. They are copied after the builtin static files,
# so a file named "default.css" will overwrite the builtin "default.css".
html_static_path = ["_static"]

# Custom styling for the documentation theme.
html_css_files = ["custom.css"]

# Browser tab icon, rendered from
# docs/_static/brand/python-epo-ops-client-favicon.svg.
html_favicon = "_static/brand/python-epo-ops-client-favicon.ico"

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
    r"https://developers\.epo\.org/home-page",
    r"https://developers\.epo\.org/user/register",
    r"https://developers\.epo\.org/ops-v3-2/apis",
    # GitHub often rate-limits this page, and Sphinx then sleeps for a minute.
    r"https://github\.com/ip-tools/python-epo-ops-client/blob/main/LICENSE",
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
#
# Static social preview image (1200x630), rendered from
# docs/_static/social/python-epo-ops-client.svg with
# docs/_static/brand/python-epo-ops-client.svg. The explicit dimensions and
# MIME type help Signal, Telegram, and Discourse render a large preview card.
ogp_site_url = "https://python-epo-ops-client.readthedocs.io/"
ogp_description_length = 300
ogp_site_name = "python-epo-ops-client"
ogp_image = "_static/social/python-epo-ops-client.jpg"
ogp_image_alt = (
    "python-epo-ops-client logo with twelve amber dots around a blue document "
    "tile above the tagline Python client for EPO Open Patent Services"
)
ogp_use_first_image = False
ogp_type = "website"
ogp_enable_meta_description = True
ogp_custom_meta_tags = [
    '<meta property="og:image:width" content="1200" />',
    '<meta property="og:image:height" content="630" />',
    '<meta property="og:image:type" content="image/jpeg" />',
    '<meta name="twitter:card" content="summary_large_image" />',
]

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
