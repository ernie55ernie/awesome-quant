"""
clean_text(), which update_readme.py and classify.py share (#65): it decodes HTML entities and puts text on one
line, with "|" escaped for the README's Markdown tables.
"""

from __future__ import annotations

import html


def clean_text(value: str | None) -> str:
    if not value:
        return ""
    value = html.unescape(value)
    value = value.replace("\n", " ").replace("|", "\\|")
    value = " ".join(value.split())
    return value.strip()
