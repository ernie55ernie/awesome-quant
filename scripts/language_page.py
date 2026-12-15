"""
The language page for update_readme.py (#15). LANGUAGES.md lists the README's GitHub repos under the main language
GitHub gives each, and the README's language badges link to its headings.

A repo's main language is the one most of its code is in, so a Python project made mostly of notebooks is under
Jupyter Notebook. Papers, models and datasets have none, nor do some repos, and the page leaves them out. It leaves
out the awesome lists in Source Lists too: a list's main language is that of the code that builds it, not of the
repos it lists.
"""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from typing import Any

from scripts.github_metadata import is_github_record, star_count
from scripts.text_utils import clean_text, heading_anchor, quoted_description

# The page's file, next to the README. The daily job commits it with the README.
PAGE_NAME = "LANGUAGES.md"
TITLE = "Awesome Quant by Language"
# The languages with a badge in the README, in this order: the ones #15 names. A language has its badge only while
# the page lists a repo in it, so no badge leads to a heading the page doesn't have.
BADGE_LANGUAGES = ("Python", "C++", "Rust", "Julia", "Go")
# The README section of awesome lists, which the page leaves out: under the language of the code that builds it, a
# list would look like a project in that language.
LISTS_SECTION = "Source Lists"

Listed = list[tuple[dict[str, Any], str]]  # repos, each with the section that lists it


def page_sections(sections: Mapping[str, list[dict[str, Any]]]) -> dict[str, list[dict[str, Any]]]:
    """The sections whose repos the page can list: all but LISTS_SECTION."""
    return {section: repos for section, repos in sections.items() if section != LISTS_SECTION}


def repos_by_language(sections: Mapping[str, list[dict[str, Any]]]) -> dict[str, Listed]:
    """The GitHub repos the sections list, except the awesome lists in LISTS_SECTION, by the main language GitHub
    gives each, with the section that lists each: the language with the most repos first, and each language's repos
    most starred first. Ties go by name, whatever its case, as GitHub writes a few languages in lower case, such as
    jq."""
    by_language: dict[str, Listed] = {}
    for section, repos in page_sections(sections).items():
        for repo in repos:
            if is_github_record(repo) and repo.get("language"):
                by_language.setdefault(repo["language"], []).append((repo, section))
    for listed in by_language.values():
        listed.sort(key=lambda pair: (-star_count(pair[0]), str(pair[0].get("full_name") or "").lower()))
    return dict(sorted(by_language.items(), key=lambda item: (-len(item[1]), item[0].lower())))


def page_anchors(languages: Iterable[str]) -> dict[str, str]:
    """The anchor GitHub gives each language's heading on the page, for the languages in the page's order. Like
    GitHub, it adds "-1" to the second heading whose anchor an earlier one has, "-2" to the third, and so on: C++, C#
    and C each make "c", so the first of them on the page gets "c", and the next "c-1"."""
    languages = list(languages)
    seen: dict[str, int] = {}
    anchors: dict[str, str] = {}
    for heading in (TITLE, "Contents", *languages):
        anchor = heading_anchor(heading)
        count = seen.get(anchor, 0)
        seen[anchor] = count + 1
        anchors[heading] = f"{anchor}-{count}" if count else anchor
    return {language: anchors[language] for language in languages}


def language_badges(sections: Mapping[str, list[dict[str, Any]]]) -> str:
    """The README's line of language badges: each language of BADGE_LANGUAGES that the page lists a repo in, with its
    number of repos there, linking to its heading on the page, then a link to the whole page. If the page lists no
    repo, it has no language, and there's no line."""
    by_language = repos_by_language(sections)
    if not by_language:
        return ""
    anchors = page_anchors(by_language)
    badges = [f"[`{language}`]({PAGE_NAME}#{anchors[language]}) {len(by_language[language]):,}"
              for language in BADGE_LANGUAGES if language in by_language]
    return "**Repos by language:** " + " · ".join([*badges, f"[all languages]({PAGE_NAME})"])


def page_entry(repo: Mapping[str, Any], section: str) -> str:
    """A repo's entry on the page: its name, its description as the README quotes it, its stars, and a link to the
    README section that lists it."""
    name = clean_text(repo.get("full_name"))
    description = quoted_description(repo.get("description"))
    return (f"- [{name}]({repo.get('html_url', '')}) — {description} ⭐ {star_count(repo):,} · "
            f"listed in [{section}](README.md#{heading_anchor(section)})")


def generate_language_page(sections: Mapping[str, list[dict[str, Any]]]) -> str:
    """LANGUAGES.md, for the sections the README lists: a contents list of the languages with their numbers of
    repos, then a heading for each language over its repos, in repos_by_language()'s order (#15)."""
    by_language = repos_by_language(sections)
    anchors = page_anchors(by_language)
    github_repos = sum(is_github_record(repo) for repos in page_sections(sections).values() for repo in repos)
    lines = [
        # As in the README, above the title, so anyone editing the file sees it first.
        "<!-- Generated every day with README.md by scripts/update_readme.py, so edits to this file are lost. "
        "To change the list, see CONTRIBUTING.md. -->",
        "",
        f"# {TITLE}",
        "",
        f"Of the {github_repos:,} GitHub repos the [README](README.md) lists outside {LISTS_SECTION}, the "
        f"{sum(map(len, by_language.values())):,} that GitHub gives a main language are here, under that language: "
        "the one most of a repo's code is in, so a Python project made mostly of notebooks is under Jupyter "
        "Notebook. Each entry links the README section that lists it. Papers, models and datasets have no language. "
        f"The awesome lists in {LISTS_SECTION} aren't here: a list's main language is that of the code that builds "
        "it, not of the repos it lists.",
        "",
    ]
    if by_language:
        lines += ["## Contents", ""]
        lines += [f"- [{language}](#{anchors[language]}) {len(listed):,}" for language, listed in by_language.items()]
        lines.append("")
    for language, listed in by_language.items():
        lines += [f"## {language}", ""]
        lines += [page_entry(repo, section) for repo, section in listed]
        lines.append("")
    return "\n".join(lines)
