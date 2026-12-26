# -*- coding: utf-8 -*-
#
# Sphinx config for the spat tutorial site (rspatial.org/spat).
# Mirrors web/terra/source/conf.py, but tuned for Python content authored as
# MyST-NB notebooks (.md with executable code-cells).
#

import os
import sys


def setup(app):
    app.add_css_file("custom.css")


# -- General configuration -----------------------------------------------------

extensions = [
    "myst_nb",
    "sphinx.ext.mathjax",
    "sphinx.ext.intersphinx",
    "sphinx_copybutton",
    "sphinx_design",
]

# Source files: .md is parsed by MyST (and executed by myst-nb when it has a
# jupytext header), .ipynb is executed and rendered, .rst is plain Sphinx.
source_suffix = {
    ".rst": "restructuredtext",
    ".md": "myst-nb",
    ".ipynb": "myst-nb",
}

# Templates from the bundled rtheme (gives us the rspatial footer / banner).
templates_path = ["../rtheme/templates"]

master_doc = "index"

project = "Spatial Data Science with Python"
copyright = "2020-2026, Robert J. Hijmans"
author = "Robert J. Hijmans"

language = "en"

exclude_patterns = [
    "**.ipynb_checkpoints",
    "**/_build/**",
]

pygments_style = "sphinx"

todo_include_todos = False


# -- MyST / MyST-NB ------------------------------------------------------------

myst_enable_extensions = [
    "colon_fence",
    "deflist",
    "dollarmath",
    "amsmath",
    "linkify",
    "substitution",
]
myst_heading_anchors = 3

# Notebook execution policy.
#   "off"   — render notebooks without running them
#   "cache" — execute and cache results; reused unless the source changed
#   "force" — always re-execute
#
# Default: pick "cache" automatically when spat can be imported (so outputs
# show up out of the box on Linux/WSL/CI), otherwise fall back to "off" so
# Windows hosts that can't build the C++ extension still produce a site.
# Override by setting SPAT_NB_EXEC in the environment.
def _default_exec_mode() -> str:
    try:
        import importlib.util
        if importlib.util.find_spec("spat") is not None:
            return "cache"
    except Exception:
        pass
    return "off"


nb_execution_mode = os.environ.get("SPAT_NB_EXEC", _default_exec_mode())
if nb_execution_mode == "off":
    print(
        "[spat docs] nb_execution_mode='off' — code cell outputs will NOT be "
        "rendered. Install 'spat' in the build environment, or set "
        "SPAT_NB_EXEC=cache (or =force) to enable execution.",
        flush=True,
    )
nb_execution_timeout = 900

# Chapters that cannot be executed everywhere are rendered without output.
nb_execution_excludepatterns = []


def _has_earthdata_login() -> bool:
    if os.environ.get("EARTHDATA_TOKEN") or (
        os.environ.get("EARTHDATA_USERNAME") and os.environ.get("EARTHDATA_PASSWORD")
    ):
        return True
    for name in (".netrc", "_netrc"):
        netrc = os.path.join(os.path.expanduser("~"), name)
        if os.path.exists(netrc):
            with open(netrc) as f:
                return "urs.earthdata.nasa.gov" in f.read()
    return False


# downloading MODIS data requires a (free) NASA Earthdata account
if not _has_earthdata_login():
    nb_execution_excludepatterns.append("modis/2-download.md")

# these chapters use the file that is downloaded in modis/2-download.md
_modis = os.path.join(
    os.path.dirname(os.path.abspath(__file__)), "..", "data", "modis",
    "MOD09A1.A2009361.h21v08.061.2021149144347.hdf",
)
if not os.path.exists(_modis):
    nb_execution_excludepatterns += [
        "modis/3-explore.md", "modis/4-quality.md", "modis/5-processing.md"
    ]
if nb_execution_excludepatterns and nb_execution_mode != "off":
    print("[spat docs] not executed: " + ", ".join(nb_execution_excludepatterns), flush=True)
nb_execution_allow_errors = False
nb_merge_streams = True
# warnings from other packages
nb_output_stderr = "remove"
# for the PDFs, use the text version of the regression summaries
nb_mime_priority_overrides = [("latex", "text/latex", None)]


# -- HTML output ---------------------------------------------------------------

html_theme = "sphinx_rtd_theme"
html_theme_options = {}
html_theme_path = ["../rtheme/theme/"]
html_title = "R Spatial \u2014 Python"
html_static_path = ["_static"]
html_show_sphinx = False
html_show_copyright = False

htmlhelp_basename = "spatdoc"


# -- Intersphinx (cross-link to upstream Python docs) --------------------------

intersphinx_mapping = {
    "python": ("https://docs.python.org/3", None),
    "numpy": ("https://numpy.org/doc/stable", None),
    "pandas": ("https://pandas.pydata.org/docs", None),
    "matplotlib": ("https://matplotlib.org/stable", None),
}


# -- LaTeX: one PDF for each section -------------------------------------------

latex_engine = "xelatex"
# use the default (Latin Modern) fonts; these come with each LaTeX distribution
latex_elements = {"papersize": "letterpaper", "fontpkg": ""}
latex_documents = [
    (f"{section}/index", f"{name}.tex", title, author, "howto")
    for section, name, title in [
        ("spatial", "Spatialdata", "Spatial data with spat"),
        ("analysis", "analysis", "Spatial data analysis"),
        ("rs", "rs", "Remote sensing image analysis"),
        ("modis", "modis", "Processing MODIS data"),
        ("cases", "cases", "Case studies"),
        ("sdm", "SDM", "Species Distribution Modeling"),
        ("pkg", "spatPackage", "The spat package"),
        ("rosu", "ROSU", "Geographic Information Analysis"),
    ]
]
