"""Sphinx configuration for Mount Angel Abbey Library (Alvar Aalto, 1970)."""

from __future__ import annotations

import os
import sys
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[1]
_WORKSPACE_ROOT = _REPO_ROOT.parent
_PROJECTS_ROOT = _WORKSPACE_ROOT.parent

for _extra_path in (
    _REPO_ROOT / "src",
    _REPO_ROOT,
):
    if _extra_path.exists() and str(_extra_path) not in sys.path:
        sys.path.insert(0, str(_extra_path))

from photon_platform.publish.global_conf import *

import phiarchitect.mountangel as module

version = module.__version__

org = "phiarchitect"
org_name = "phi ARCHITECT"

repo = "mount_angel"
repo_name = "Mount Angel Abbey Library"

setup_globals(org, org_name, repo, repo_name)

# Restrict intersphinx_mapping strictly to offline local inventories present on disk:
for _key in list(intersphinx_mapping.keys()):
    _entry = intersphinx_mapping[_key]
    _target = _entry[1] if isinstance(_entry, tuple) and len(_entry) >= 2 else None
    _local_file = _target[0] if isinstance(_target, tuple) and _target else _target
    if not (isinstance(_local_file, str) and Path(_local_file).is_file()):
        intersphinx_mapping.pop(_key, None)

for _name, _url, _inv in (
    (
        "phiarchitect",
        "https://phiarchitect.com",
        _WORKSPACE_ROOT / "phiarchitect.com" / "docs" / "objects.inv",
    ),
    (
        "fabrica",
        "https://phiarchitect.github.io/fabrica",
        _WORKSPACE_ROOT / "fabrica" / "docs" / "objects.inv",
    ),
    (
        "holonica",
        "https://phiarchitect.github.io/holonica",
        _WORKSPACE_ROOT / "holonica" / "docs" / "objects.inv",
    ),
    (
        "orders",
        "https://phiarchitect.github.io/orders",
        _WORKSPACE_ROOT / "orders" / "docs" / "objects.inv",
    ),
    (
        "geometor",
        "https://geometor.com",
        _PROJECTS_ROOT / "geometor" / "geometor.com" / "docs" / "objects.inv",
    ),
):
    if _inv.is_file():
        intersphinx_mapping[_name] = (_url, (os.fspath(_inv), None))

html_theme = "foundation"
site_title = "Mount Angel Abbey Library"
html_title = f"{site_title} • {org_name}"
blog_title = site_title
project = site_title
author = "phi ARCHITECT"
copyright = "2026, phi ARCHITECT · Study of Alvar Aalto's Mount Angel Abbey Library (1970)"

html_logo = "_static/medallion.svg"
html_favicon = "_static/favicon.ico"
html_baseurl = "https://phiarchitect.github.io/mount_angel/"
html_base_url = "https://phiarchitect.github.io/mount_angel/"
blog_baseurl = "https://phiarchitect.github.io/mount_angel/"

html_static_path: list[str] = ["_static"]
html_extra_path: list[str] = ["_extra"]

html_css_files = [
    *list(globals().get("html_css_files", [])),
    "css/image_lightbox.css",
    "css/mountangel.css",
]
html_js_files = [
    *list(globals().get("html_js_files", [])),
    "js/image_lightbox.js",
]

autoapi_dirs = [
    str(_REPO_ROOT / "src" / "phiarchitect"),
    str(_REPO_ROOT / "ingetrazo_3d"),
]
autoapi_add_toctree_entry = False
napoleon_use_ivar = True

for _pat in (
    "intro.rst",
    "_extra",
    "modules/api/phiarchitect/mountangel/index.rst",
    "modules/api/ingetrazo_3d/index.rst",
):
    if _pat not in exclude_patterns:
        exclude_patterns.append(_pat)

suppress_warnings = [
    "autoapi.python_import_resolution",
    "toc.not_included",
]
