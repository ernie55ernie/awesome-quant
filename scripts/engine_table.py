"""
The table for update_readme.py that opens the README's Backtesting section (#15). It compares leading engines: how
each runs a backtest, what its strategies are written in, and whether it trades live.

No API says these things, so they're curated in data/backtesting_engines.json. Each claim there gives the value the
table shows, the page that says so, which the table links, and the page's own words, so a reviewer can find them.
The stars, last push and license come from the run's records, as in the README's entries.
"""

from __future__ import annotations

import re
import sys
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any

from scripts.github_metadata import GITHUB_FULL_NAME_RE, is_github_record, star_count
from scripts.text_utils import clean_text, license_name

TABLE_SECTION = "Backtesting"

# The ways to run a backtest that #15 names, in its order, which is the table's.
APPROACHES = ("Vectorized", "Event-driven", "Tick and order book")

INTRO = (
    "The table compares how some leading engines, from this section and others, run a backtest. A *vectorized* engine "
    "computes a strategy over a whole price history at once. An *event-driven* one feeds the strategy one bar or event "
    "at a time, as live trading would. A *tick and order book* one can replay every trade and quote, and fill orders "
    "against an order book rebuilt from Level 2 or Level 3 data. Each claim links to the page that makes it, and a "
    "dash under Live trading means the engine's pages don't say you can trade live with it."
)
HEADER = "| Engine | Approach | Strategies in | Live trading | Stars | Updated | License |"
ALIGNMENT = "| --- | --- | --- | --- | ---: | --- | --- |"

CLAIMS = ("approach", "strategies_in", "live_trading")
ENGINE_KEYS = {"repo", *CLAIMS, "notes"}
CLAIM_KEYS = {"value", "source", "quotes"}
# What would split a table row, or end the link a value is the text of.
NOT_IN_VALUES = re.compile(r"[|\[\]\r\n]")
# A URL a Markdown link takes as it is: no space, parenthesis or angle bracket to end it early, nor "|" to split
# the row.
SOURCE_URL_RE = re.compile(r"https://[^\s()<>|]+")


@dataclass(frozen=True)
class Claim:
    """What a page says about an engine: the value the table shows, the page's URL, and its words that say so."""

    value: str
    source: str
    quotes: tuple[str, ...]


@dataclass(frozen=True)
class Engine:
    """An engine the table compares, by its repo's owner/name and the GitHub id of its curated entry, if that has one.
    Its live_trading is None if its pages don't say you can trade live with it."""

    repo: str
    approach: Claim
    strategies_in: Claim
    live_trading: Claim | None
    repo_id: int | None = None


def parse_claim(claim: Any, what: str) -> Claim:
    """A claim from the file: a line of text for the table, the https URL of the page that says so, and a list of
    that page's words. Raises ValueError, naming the claim as what, if it isn't one."""
    if not isinstance(claim, Mapping) or set(claim) != CLAIM_KEYS:
        raise ValueError(f"{what} should be a mapping of value, source and quotes")
    value, source, quotes = claim["value"], claim["source"], claim["quotes"]
    if not isinstance(value, str) or not value.strip() or NOT_IN_VALUES.search(value):
        raise ValueError(f"{what}'s value should be a line of text without |, [ or ], not {value!r}")
    if not isinstance(source, str) or not SOURCE_URL_RE.fullmatch(source):
        raise ValueError(f"{what}'s source should be the https URL of the page that says so, not {source!r}")
    if not isinstance(quotes, list) or not quotes or not all(isinstance(q, str) and q.strip() for q in quotes):
        raise ValueError(f"{what}'s quotes should list that page's words that say so")
    return Claim(value, source, tuple(quotes))


def parse_engines(data: Any, repo_ids: Mapping[str, int] | None = None) -> list[Engine]:
    """The engines in data/backtesting_engines.json, from its parsed JSON. Each is a repo's owner/name and its three
    claims: its approach, which is one of APPROACHES, what its strategies are written in, and whether it trades live,
    which is null if its pages don't say. It can have notes too, for reviewers. Raises ValueError, saying what's
    wrong and where, if the data isn't a list of those, or lists an engine twice.

    repo_ids are the curated repos' GitHub ids by lower-case owner/name, as load_curated_mappings() gives them. Each
    engine gets its own, which the table finds it by (#44)."""
    if not isinstance(data, list):
        raise ValueError("expected a list of engines")
    engines: list[Engine] = []
    seen: set[str] = set()
    for number, entry in enumerate(data, 1):
        if not isinstance(entry, Mapping):
            raise ValueError(f"engine {number} isn't a mapping")
        repo = entry.get("repo")
        if not isinstance(repo, str) or not GITHUB_FULL_NAME_RE.fullmatch(repo):
            raise ValueError(f"engine {number}'s repo should be a GitHub repo's owner/name, not {repo!r}")
        if repo.lower() in seen:
            raise ValueError(f"{repo} is listed twice")
        seen.add(repo.lower())
        unknown = sorted(set(entry) - ENGINE_KEYS)
        if unknown:
            raise ValueError(f"{repo} has keys the table doesn't use: {', '.join(unknown)}")
        missing = [claim for claim in CLAIMS if claim not in entry]
        if missing:
            raise ValueError(f"{repo} has no {', '.join(missing)}")
        if not isinstance(entry.get("notes", ""), str):
            raise ValueError(f"{repo}'s notes should be text")
        approach = parse_claim(entry["approach"], f"{repo}'s approach")
        if approach.value not in APPROACHES:
            raise ValueError(f"{repo}'s approach is {approach.value!r}, not one of {', '.join(APPROACHES)}")
        live_trading = entry["live_trading"]
        engines.append(Engine(
            repo=repo,
            approach=approach,
            strategies_in=parse_claim(entry["strategies_in"], f"{repo}'s strategies_in"),
            live_trading=None if live_trading is None else parse_claim(live_trading, f"{repo}'s live_trading"),
            repo_id=(repo_ids or {}).get(repo.lower()),
        ))
    return engines


def claim_link(claim: Claim) -> str:
    return f"[{claim.value}]({claim.source})"


def engine_table(engines: Sequence[Engine], records: Iterable[dict[str, Any]]) -> list[str]:
    """The lines that open the README's Backtesting section: the intro, then the table, with a row for each engine
    the README lists, by approach, in APPROACHES's order, and then the most starred first, ties going by name.

    records are the README's entries. An engine with a curated id is found by it, as the run finds a curated repo
    (#44): when GitHub renames the repo, the README lists it under the new name, and another repo can take the old
    one. An engine without an id is found by its name. One the README doesn't list is left out, with a warning, so
    the table only links repos the list has. If no engine is left, there are no lines."""
    github = [record for record in records if is_github_record(record) and record.get("full_name")]
    by_id = {record["id"]: record for record in github if record.get("id")}
    by_name = {record["full_name"].lower(): record for record in github}
    rows: list[tuple[Engine, dict[str, Any]]] = []
    for engine in engines:
        record = by_id.get(engine.repo_id) if engine.repo_id else by_name.get(engine.repo.lower())
        if record is None:
            print(f"::warning::The README doesn't list {engine.repo}, so the backtesting engines table leaves it out",
                  file=sys.stderr)
        else:
            rows.append((engine, record))
    if not rows:
        return []
    rows.sort(key=lambda row: (APPROACHES.index(row[0].approach.value), -star_count(row[1]), row[0].repo.lower()))
    lines = [INTRO, "", HEADER, ALIGNMENT]
    for engine, record in rows:
        pushed_at = record.get("pushed_at")
        cells = (
            f"[{clean_text(record['full_name'])}]({record['html_url']})",
            claim_link(engine.approach),
            claim_link(engine.strategies_in),
            claim_link(engine.live_trading) if engine.live_trading else "—",
            f"{star_count(record):,}",
            pushed_at[:10] if pushed_at else "N/A",
            license_name(record.get("license")),
        )
        lines.append(f"| {' | '.join(cells)} |")
    # A blank line ends the table, so the entries after it aren't read as its rows.
    return [*lines, ""]
