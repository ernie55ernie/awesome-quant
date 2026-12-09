r"""
clean_text(), which update_readme.py and classify.py share (#65): it decodes HTML entities, puts text on one line,
and escapes "|" as "\|", which Markdown shows as "|".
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
