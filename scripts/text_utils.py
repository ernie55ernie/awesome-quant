r"""
Text helpers that update_readme.py, classify.py, papers.py, language_page.py and engine_table.py share. clean_text()
decodes HTML entities, puts text on one line, and escapes "|" as "\|", which Markdown shows as "|" (#65).
sentence_ends() finds where a text's sentences end (#35), entry_description() gives the part of a description that a
list entry quotes (#42), quoted_description() what a repo's entry shows for its description, in the README and on
the language page, license_name() how the README names a repo's license, in its entries and the engines table, and
heading_anchor() gives the anchor GitHub gives a heading (#15).
"""

from __future__ import annotations

import html
import re
from collections.abc import Iterator, Mapping
from typing import Any

# A full stop after an initial ends neither an author list nor a sentence. An initial is a capital, or "Ch", "Ph",
# "Sh" or "Th", and "-" can join initials or start one: "T. J. Barton", "U.S.", "Ph. Claudin", "J.-P. Bouchaud",
# and "J. -P. Bouchaud", as arXiv also writes it. A full stop after these abbreviations doesn't end a sentence
# either, as in "e.g.", "et al." or "Fig. 2".
INITIAL_RE = re.compile(r"-?(?:[A-Z]|[CPST]h)(?:[.-]+-?(?:[A-Z]|[CPST]h))*")
ABBREVIATIONS = {"al", "approx", "cf", "e.g", "eq", "fig", "i.e", "vs"}
# A sentence ends with ".", "?" or "!" where the next one starts: with a capital, a digit, an opening quote or
# bracket, the "…" that Google Scholar puts for text it leaves out, or a Chinese, Japanese or Korean character,
# since those scripts have no capitals.
SENTENCE_END_RE = re.compile(r"[.!?](?=\s+(?:…|[\"'“‘(\[]?[A-Z0-9\u3040-\u30FF\u3400-\u9FFF\uAC00-\uD7AF]))")
# A list entry quotes a description's whole sentences that fit in DESCRIPTION_LIMIT characters, or if its first
# sentence is longer, that sentence cut at a word (#42).
DESCRIPTION_LIMIT = 200
# Emoji, which a list entry leaves out: pictographs (U+1F000 to U+1FAFF), symbols and dingbats (U+2600 to U+27BF),
# and stars and arrows (U+2B00 to U+2BFF), with the selectors, keycaps and tags that combine with them. A zero-width
# joiner goes only before an emoji, since other scripts use it too.
EMOJI = "\U0001F000-\U0001FAFF\u2600-\u27BF\u2B00-\u2BFF"
EMOJI_RE = re.compile(f"[{EMOJI}\uFE0E\uFE0F\u20E3\U000E0020-\U000E007F]|\u200D(?=[{EMOJI}])")
# GitHub's emoji shortcodes, such as ":fire:", which GitHub shows as emoji in the README, go too: lowercase words in
# colons, with a space or nothing on each side, so that "a:b:c", "09:30:00" and ":30:" stay.
SHORTCODE_RE = re.compile(r"(?<!\S)(?::(?=[a-z0-9_+-]*[a-z])[a-z0-9_+-]+:)+(?!\S)")


def clean_text(value: str | None) -> str:
    if not value:
        return ""
    value = html.unescape(value)
    value = value.replace("\n", " ").replace("|", "\\|")
    value = " ".join(value.split())
    return value.strip()


def sentence_ends(text: str) -> Iterator[int]:
    """Where each of the text's sentences ends but the last: the index just after its ".", "?" or "!"."""
    for end in SENTENCE_END_RE.finditer(text):
        word = text[:end.start()].rsplit(" ", 1)[-1]
        if end.group() == "." and (word.lower() in ABBREVIATIONS or INITIAL_RE.fullmatch(word)):
            continue
        yield end.end()


def first_sentence(text: str) -> str:
    """The text's first sentence, or all of the text if no second sentence starts in it."""
    return text[:next(sentence_ends(text), len(text))]


def cut_at_word(text: str, limit: int) -> str:
    """The text, or if it's longer than `limit` characters, the text cut at the last space that leaves room for
    "…"."""
    if len(text) <= limit:
        return text
    space = text.rfind(" ", 0, limit)
    cut = text[:space] if space > 0 else text[:limit - 1]
    return cut.rstrip(" ,;:…") + "…"


def entry_description(text: str) -> str:
    """What a list entry quotes of a description (#42): the text without emoji or emoji shortcodes, and if it's
    longer than DESCRIPTION_LIMIT characters, its whole sentences that fit, or its first sentence cut at a word. A
    description is quoted, not rewritten: the words, and any claim they make, are its authors'."""
    text = " ".join(SHORTCODE_RE.sub("", EMOJI_RE.sub("", text)).split())
    if len(text) <= DESCRIPTION_LIMIT:
        return text
    fitting = [end for end in sentence_ends(text) if end <= DESCRIPTION_LIMIT]
    return text[:fitting[-1]] if fitting else cut_at_word(text, DESCRIPTION_LIMIT)


def quoted_description(description: str | None) -> str:
    """What a repo's entry shows for its description, in the README and on the language page: what
    entry_description() quotes of it, or "No description provided." if that leaves nothing, as it does of a
    description of only emoji."""
    return entry_description(clean_text(description)) or "No description provided."


NO_LICENSE = "no license"
CUSTOM_LICENSE = "custom license"


def license_name(license_info: str | Mapping[str, Any] | None) -> str:
    """How the README names a repo's license (#42): by its SPDX id, such as MIT, or failing that its name. A repo
    without a license file has NO_LICENSE, since that generally means no permission to reuse its code, and one whose
    license GitHub couldn't match to a standard license, which it gives as NOASSERTION, has CUSTOM_LICENSE."""
    if isinstance(license_info, Mapping):
        license_info = license_info.get("spdx_id") or license_info.get("name")
    if not license_info:
        return NO_LICENSE
    if license_info == "NOASSERTION":
        return CUSTOM_LICENSE
    return license_info


def heading_anchor(heading: str) -> str:
    """The anchor GitHub gives a heading, for a link to it: the heading in lower case, with only its letters, digits,
    spaces and hyphens, and each space made a hyphen. GitHub also keeps underscores and letters outside a-z, which no
    section, pillar or language has. The heading's level doesn't change the anchor, so a section keeps its link under
    its pillar's heading. A page whose headings can share an anchor needs page_anchors() in language_page.py (#15)."""
    return re.sub(r"[^a-z0-9 -]", "", heading.lower()).replace(" ", "-")
