"""
Papers for update_readme.py (#35): the description saved for an arXiv paper or a Google Scholar result, and the
shorter text the paper's README entry gives.

The saved description keeps every author and the start of the abstract, or Scholar's publication details and
snippet. The README entry gives "First Author et al., Year." and the first sentence, cut to SUMMARY_LIMIT characters.
"""

from __future__ import annotations

import re
from typing import Any

from scripts.text_utils import clean_text

# The most characters an entry gives of a paper's first sentence, "…" included.
SUMMARY_LIMIT = 150

# A full stop after an initial ends neither an author list nor a sentence. An initial is a capital, or "Ch", "Ph",
# "Sh" or "Th", and "-" can join initials or start one: "T. J. Barton", "U.S.", "Ph. Claudin", "J.-P. Bouchaud",
# and "J. -P. Bouchaud", as arXiv also writes it. A full stop after these abbreviations doesn't end a sentence
# either, as in "e.g.", "et al." or "Fig. 2".
INITIAL_RE = re.compile(r"-?(?:[A-Z]|[CPST]h)(?:[.-]+-?(?:[A-Z]|[CPST]h))*")
ABBREVIATIONS = {"al", "approx", "cf", "e.g", "eq", "fig", "i.e", "vs"}
# A sentence ends with ".", "?" or "!" where the next one starts: with a capital, a digit, an opening quote or
# bracket, or the "…" that Google Scholar puts for text it leaves out.
SENTENCE_END_RE = re.compile(r"[.!?](?=\s+(?:…|[\"'“‘(\[]?[A-Z0-9]))")
# Google Scholar's publication details, "A Author, B Author - Journal, 1992 - site", or "A Author - 2000 - site"
# without a journal, then its snippet. Details in two parts, as in "A Author - site.org", have no middle part, and
# their year, if any, is in the last part. No part of the details has " - " in it.
_DETAIL = r"(?:(?! - ).)+?"
SCHOLAR_RE = re.compile(rf"(?P<authors>{_DETAIL}) - (?:(?P<middle>{_DETAIL}) - )?(?P<site>{_DETAIL})\. (?P<snippet>.*)")
YEAR_RE = re.compile(r"\b(?:19|20)\d{2}\b")


def arxiv_description(authors: list[str], abstract: str) -> str:
    """The description saved for an arXiv paper: every author, then the abstract."""
    return f"Authors: {', '.join(authors)}. {abstract}"


def scholar_description(publication_info: str, snippet: str) -> str:
    """The description saved for a Google Scholar result: its publication details, then its snippet, on one line."""
    return " ".join(f"{publication_info}. {snippet}".split())


def split_arxiv_description(description: str) -> tuple[list[str], str] | None:
    """An arXiv paper's authors and abstract, from its saved description, or None if it doesn't start with
    "Authors: ". The authors end at the first full stop that doesn't follow an initial."""
    if not description.startswith("Authors: "):
        return None
    rest = description.removeprefix("Authors: ")
    for stop in re.finditer(r"\.(?: |$)", rest):
        authors = rest[:stop.start()]
        if not INITIAL_RE.fullmatch(authors.rsplit(" ", 1)[-1]):
            return authors.split(", "), rest[stop.end():]
    return None


def split_scholar_description(description: str) -> tuple[list[str], str, str] | None:
    """A Google Scholar result's authors, year and snippet, from its saved description, or None if it isn't in that
    form. The year is the last one in the middle part of the details, as in "Available at SSRN 6073, 2001", or in
    the last part if there's no middle one. It's "" if there's no year."""
    match = SCHOLAR_RE.fullmatch(description)
    if not match:
        return None
    years = YEAR_RE.findall(match["middle"] or match["site"])
    return match["authors"].split(", "), years[-1] if years else "", match["snippet"]


def byline(authors: list[str], year: str) -> str:
    """The authors and year an entry starts with: "First Author et al., Year.", or for two authors, "First Author
    and Second Author, Year.". Google Scholar ends a list it shortened with "…", so such a list has more authors than
    it names."""
    shortened = bool(authors) and authors[-1].endswith("…")
    names = [name.strip(" …") for name in authors if name.strip(" …")]
    if len(names) == 1 and not shortened:
        who = names[0]
    elif len(names) == 2 and not shortened:
        who = f"{names[0]} and {names[1]}"
    elif names:
        who = f"{names[0]} et al."
    else:
        who = ""
    text = ", ".join(part for part in (who, year) if part)
    return text if not text or text.endswith(".") else f"{text}."


def first_sentence(text: str) -> str:
    """The text's first sentence, or all of the text if no second sentence starts in it."""
    for end in SENTENCE_END_RE.finditer(text):
        word = text[:end.start()].rsplit(" ", 1)[-1]
        if end.group() == "." and (word.lower() in ABBREVIATIONS or INITIAL_RE.fullmatch(word)):
            continue
        return text[:end.end()]
    return text


def summary(text: str) -> str:
    """The text's first sentence, cut at the last space that leaves room for "…" if it's longer than
    SUMMARY_LIMIT characters."""
    sentence = first_sentence(text)
    if len(sentence) <= SUMMARY_LIMIT:
        return sentence
    space = sentence.rfind(" ", 0, SUMMARY_LIMIT)
    cut = sentence[:space] if space > 0 else sentence[:SUMMARY_LIMIT - 1]
    return cut.rstrip(" ,;:…") + "…"


def paper_entry_text(paper: dict[str, Any]) -> str:
    """What a paper's README entry says after its title: "First Author et al., Year. First sentence."

    An arXiv paper's year is the year it was first published. A description in neither saved form gives only its
    first sentence, after the year if the paper has one.
    """
    description = clean_text(paper.get("description"))
    published = paper.get("pushed_at") or ""
    authors, year, text = [], published[:4] if published[:4].isdigit() else "", description
    if paper.get("source") == "arxiv" and (parts := split_arxiv_description(description)):
        authors, text = parts
    elif paper.get("source") == "scholar" and (parts := split_scholar_description(description)):
        authors, year, text = parts
    return " ".join(part for part in (byline(authors, year), summary(text)) if part)
