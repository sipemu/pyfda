"""mkdocs build hooks.

Adds ``scripts/`` to ``sys.path`` so build-time ``markdown-exec`` code blocks
can ``from docs_fig import fig, render`` for consistent inline SVG figures.
"""
from __future__ import annotations

import os
import re
import sys

_SCRIPTS = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "scripts"))
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)
# NOTE: some mkdocs/markdown-exec setups execute code blocks with a sys.path
# that does not retain this insert, so the canonical mechanism is the
# `PYTHONPATH=scripts` env var (see the Makefile and docs.yml workflow). This
# hook is a best-effort fallback for `mkdocs serve` / local runs.

# `scripts/run_page_fences.py` checks that each exec fence prints the
# FDARS_FENCE_OK sentinel. Readers should not see it, so drop it from the page
# source before markdown-exec shows and runs the fences.
_SENTINEL_LINE = re.compile(r'^[ \t]*print\(f?"FDARS_FENCE_OK"\)[ \t]*\n', re.M)
_SENTINEL_ARG = re.compile(r',\s*"\s*FDARS_FENCE_OK"')
_SENTINEL_SUFFIX = re.compile(r'\s+FDARS_FENCE_OK(?=")')


def on_page_markdown(markdown, **kwargs):
    if "FDARS_FENCE_OK" not in markdown:
        return markdown
    markdown = _SENTINEL_LINE.sub("", markdown)
    markdown = _SENTINEL_ARG.sub("", markdown)
    return _SENTINEL_SUFFIX.sub("", markdown)
