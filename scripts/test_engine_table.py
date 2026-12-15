#!/usr/bin/env python3
"""
Offline tests of the table that opens the README's Backtesting section and compares leading engines (#15):
1. Each engine in data/backtesting_engines.json is curated, with its GitHub id, so the README always lists it, and
   the engines there cover each of the approaches #15 names: vectorized, event-driven, and tick and order book.
2. An engine's claims are its approach, one of those three, what its strategies are written in, and whether it trades
   live, which can be null. Each gives the value the table shows, the https URL of the page that says so, and that
   page's words. An entry that isn't that, a key the table doesn't use, or an engine listed twice raises an error
   that says what's wrong and where. Each engine gets the id of its curated entry, if that has one.
3. The table has a row for each engine the README lists, wherever it lists it, by approach in #15's order and then
   the most starred first, ties going by name whatever its case. An engine with a curated id is found by it, so it
   keeps its row when GitHub renames its repo, and a repo that takes its old name doesn't get the row (#44). A row
   links each claim to its source, shows a dash for an engine that doesn't say it trades live, and takes the repo's
   name, link, stars, last push and license from its record, as the README's entries do. An engine the README
   doesn't list is left out with a warning, and with none left there's no table. The intro names each approach
   and says what the dash means.
4. The table opens the Backtesting section, above its entries, and the README has no table without engines.

test_update_readme.py checks that the run reads the file first and stops on one it can't use (item 46).
"""

import contextlib
import io
import json
import re
import sys
import unittest
from pathlib import Path

# Add repo root to sys.path
_repo_root = Path(__file__).resolve().parent.parent
if str(_repo_root) not in sys.path:
    sys.path.insert(0, str(_repo_root))

import scripts.engine_table as et
import scripts.update_readme as ur
from scripts.test_github_metadata import saved_record

QUOTE = "The engine's own words"


def claim(value, source="https://example.com/engine"):
    return {"value": value, "source": source, "quotes": [QUOTE]}


def engine_entry(repo="owner/engine", approach="Event-driven", strategies_in="Python", live_trading="Yes", **extra):
    """An engine as data/backtesting_engines.json has it. A live_trading of None is the file's null."""
    return {
        "repo": repo,
        "approach": claim(approach),
        "strategies_in": claim(strategies_in),
        "live_trading": None if live_trading is None else claim(live_trading),
        **extra,
    }


def table(entries, records):
    """The table's lines for the engines, and the warnings it gave."""
    with contextlib.redirect_stderr(io.StringIO()) as log:
        lines = et.engine_table(et.parse_engines(entries), records)
    return lines, log.getvalue()


def row_names(lines):
    return [re.match(r"\| \[([^\]]+)\]", line).group(1) for line in lines if line.startswith("| [")]


class TestTheRepoEngines(unittest.TestCase):
    """The engines in the repo's data/backtesting_engines.json."""

    def setUp(self):
        self.engines = ur.load_engines()

    def test_every_engine_is_curated(self):
        """A curated repo is listed whatever its stars or activity, so its row can't leave the table when a repo
        that isn't curated would leave the list. Its id keeps the row there when GitHub renames the repo."""
        curated = {name.lower() for name in json.loads(ur.CURATED_MAPPINGS_PATH.read_text(encoding="utf-8"))}
        self.assertTrue(self.engines)
        self.assertEqual([engine.repo for engine in self.engines if engine.repo.lower() not in curated], [])
        self.assertEqual([engine.repo for engine in self.engines if not engine.repo_id], [])

    def test_the_engines_cover_each_approach_15_names(self):
        self.assertEqual({engine.approach.value for engine in self.engines}, set(et.APPROACHES))

    def test_each_engine_gets_a_row(self):
        with contextlib.redirect_stderr(io.StringIO()) as log:
            lines = et.engine_table(self.engines, [saved_record(engine.repo, id=engine.repo_id)
                                                   for engine in self.engines])
        warnings = log.getvalue()
        self.assertEqual(sorted(row_names(lines)), sorted(engine.repo for engine in self.engines))
        self.assertEqual(warnings, "")
        # Each row has the header's cells, so no value splits a row.
        rows = [line for line in lines if line.startswith("|")]
        self.assertEqual({row.count(" | ") for row in rows}, {et.HEADER.count(" | ")})


class TestParseEngines(unittest.TestCase):
    """What the table takes from the file, and the problem it reports with what it can't take."""

    def test_an_engine_has_its_claims(self):
        engines = et.parse_engines([
            engine_entry(live_trading="Rust only", notes="For reviewers"),
            engine_entry("owner/other", approach="Vectorized", live_trading=None),
        ])
        claimed = et.Claim("Rust only", "https://example.com/engine", (QUOTE,))
        self.assertEqual(engines[0], et.Engine(
            "owner/engine", et.Claim("Event-driven", "https://example.com/engine", (QUOTE,)),
            et.Claim("Python", "https://example.com/engine", (QUOTE,)), claimed))
        self.assertIsNone(engines[1].live_trading)
        self.assertEqual(engines[1].approach.value, "Vectorized")

    def test_an_engine_gets_the_id_of_its_curated_entry(self):
        engines = et.parse_engines([engine_entry("Owner/Engine"), engine_entry("owner/other")],
                                   {"owner/engine": 123, "owner/unlisted": 456})
        self.assertEqual([engine.repo_id for engine in engines], [123, None])

    def test_a_file_the_table_cant_use_raises_an_error_that_says_what_is_wrong(self):
        def without(key):
            entry = engine_entry()
            del entry[key]
            return [entry]

        def changed(key, **fields):
            entry = engine_entry()
            entry[key] = {**entry[key], **fields}
            return [entry]

        def claim_without(key, field):
            entry = engine_entry()
            del entry[key][field]
            return [entry]

        cases = [
            ("a mapping, not a list", {"engines": []}, "expected a list of engines"),
            ("a name, not an engine", ["owner/engine"], "engine 1 isn't a mapping"),
            ("no repo", without("repo"), "engine 1's repo should be a GitHub repo's owner/name, not None"),
            ("a repo that isn't owner/name", [engine_entry(), engine_entry("engine")], "engine 2's repo should be a "
             "GitHub repo's owner/name, not 'engine'"),
            ("a repo with a line break after it", [engine_entry("owner/engine\n")],
             "owner/name, not 'owner/engine\\n'"),
            ("the same repo twice, in other case", [engine_entry(), engine_entry("Owner/Engine")],
             "Owner/Engine is listed twice"),
            ("a misspelled key", [engine_entry(note="For reviewers")], "owner/engine has keys the table doesn't use: "
             "note"),
            ("no live_trading, not even null", without("live_trading"), "owner/engine has no live_trading"),
            ("no approach", without("approach"), "owner/engine has no approach"),
            ("notes that aren't text", [engine_entry(notes=["For reviewers"])], "owner/engine's notes should be text"),
            ("an approach #15 doesn't name", [engine_entry(approach="Vectorised")],
             "owner/engine's approach is 'Vectorised', not one of Vectorized, Event-driven, Tick and order book"),
            ("a null approach", [engine_entry() | {"approach": None}],
             "owner/engine's approach should be a mapping of value, source and quotes"),
            ("a claim given as text", [engine_entry() | {"strategies_in": "Python"}],
             "owner/engine's strategies_in should be a mapping of value, source and quotes"),
            ("a claim without quotes", claim_without("live_trading", "quotes"),
             "owner/engine's live_trading should be a mapping of value, source and quotes"),
            ("a claim with another key", changed("approach", note="x"),
             "owner/engine's approach should be a mapping of value, source and quotes"),
            ("a blank value", changed("strategies_in", value=" "), "owner/engine's strategies_in's value should be "
             "a line of text without |, [ or ], not ' '"),
            ("a value that isn't text", changed("strategies_in", value=["Python"]), "value should be a line of text"),
            ("a value with |", changed("live_trading", value="Yes | IB"), "value should be a line of text"),
            ("a value with a line break", changed("live_trading", value="Yes\nIB"), "value should be a line of text"),
            ("a value with [", changed("live_trading", value="Yes [IB]"), "value should be a line of text"),
            ("an http source", changed("approach", source="http://example.com/engine"),
             "owner/engine's approach's source should be the https URL of the page that says so, not "
             "'http://example.com/engine'"),
            ("a source with a space", changed("approach", source="https://example.com/the engine"), "https URL"),
            ("a source with a parenthesis", changed("approach", source="https://example.com/engine_(Python)"),
             "https URL"),
            ("a source with a |", changed("approach", source="https://example.com/a|b"), "https URL"),
            ("no source", changed("approach", source=None), "https URL"),
            ("quotes given as text", changed("approach", quotes="Words"),
             "owner/engine's approach's quotes should list that page's words that say so"),
            ("no quotes", changed("approach", quotes=[]), "quotes should list"),
            ("a blank quote", changed("approach", quotes=[QUOTE, " "]), "quotes should list"),
            ("a quote that isn't text", changed("approach", quotes=[QUOTE, 1]), "quotes should list"),
        ]
        for label, data, problem in cases:
            with self.subTest(case=label), self.assertRaisesRegex(ValueError, re.escape(problem)):
                et.parse_engines(data)


class TestEngineTable(unittest.TestCase):
    """The table's rows, and what each says."""

    def test_rows_go_by_approach_in_15s_order_then_by_stars(self):
        entries = [
            engine_entry("dev/ticks", approach="Tick and order book"),
            engine_entry("dev/Beta", approach="Event-driven"),
            engine_entry("dev/vectors", approach="Vectorized"),
            engine_entry("dev/most", approach="Event-driven"),
            engine_entry("dev/alpha", approach="Event-driven"),
        ]
        records = [
            saved_record("dev/ticks", stargazers_count=9000),
            saved_record("dev/Beta", stargazers_count=50),
            saved_record("dev/vectors", stargazers_count=5),
            saved_record("dev/most", stargazers_count=500),
            saved_record("dev/alpha", stargazers_count=50),
        ]
        lines, _ = table(entries, records)
        self.assertEqual(row_names(lines), ["dev/vectors", "dev/most", "dev/alpha", "dev/Beta", "dev/ticks"])

    def test_a_row_links_each_claim_to_its_source_and_takes_the_rest_from_the_record(self):
        entry = {
            "repo": "DEV/engine",
            "approach": claim("Tick and order book", "https://example.com/approach"),
            "strategies_in": claim("Python, C#", "https://example.com/languages"),
            "live_trading": claim("Rust only", "https://example.com/live"),
        }
        # GitHub names ignore case: the row has the name and link the README's entry has, whatever the file's case.
        record = saved_record("Dev/Engine", stargazers_count=12345, pushed_at="2026-12-01T10:00:00Z",
                              license={"key": "lgpl-3.0", "name": "GNU LGPL v3.0", "spdx_id": "LGPL-3.0"})
        lines, warnings = table([entry], [record])
        self.assertEqual(lines, [
            et.INTRO,
            "",
            "| Engine | Approach | Strategies in | Live trading | Stars | Updated | License |",
            "| --- | --- | --- | --- | ---: | --- | --- |",
            "| [Dev/Engine](https://github.com/Dev/Engine) | [Tick and order book](https://example.com/approach) | "
            "[Python, C#](https://example.com/languages) | [Rust only](https://example.com/live) | 12,345 | 2026-12-01 "
            "| LGPL-3.0 |",
            "",
        ])
        self.assertEqual(warnings, "")

    def test_a_row_has_a_dash_for_an_engine_that_doesnt_say_it_trades_live_and_names_the_license_as_entries_do(self):
        entries = [engine_entry(f"dev/{name}", live_trading=None) for name in ("custom", "unlicensed", "stars")]
        records = [
            saved_record("dev/custom", license={"key": "other", "name": "Other", "spdx_id": "NOASSERTION"},
                         pushed_at="2026-11-30T23:59:59Z"),
            saved_record("dev/unlicensed", license=None, pushed_at=None, stargazers_count=7),
            # A curated entry can give its stars as "stars", and the README's entry takes them.
            saved_record("dev/stars", stargazers_count=None, stars=1500, license="MIT",
                         pushed_at="2025-02-03T04:05:06Z"),
        ]
        lines, _ = table(entries, records)
        cells = {row_names([line])[0]: line.split(" | ")[3:] for line in lines if line.startswith("| [")}
        self.assertEqual(cells, {
            "dev/stars": ["—", "1,500", "2025-02-03", "MIT |"],
            "dev/custom": ["—", "50", "2026-11-30", "custom license |"],
            "dev/unlicensed": ["—", "7", "N/A", "no license |"],
        })

    def test_an_engine_the_readme_doesnt_list_is_left_out_with_a_warning(self):
        model = {"full_name": "dev/gone", "type": "huggingface", "source": "huggingface",
                 "html_url": "https://huggingface.co/dev/gone"}
        nameless = {"html_url": "https://github.com/dev/nameless"}
        lines, warnings = table([engine_entry("dev/gone"), engine_entry("dev/listed")],
                                [model, nameless, saved_record("dev/listed")])
        self.assertEqual(row_names(lines), ["dev/listed"])
        # The warning starts a line, as GitHub requires to show it on the run's page.
        self.assertEqual(warnings, "::warning::The README doesn't list dev/gone, so the backtesting engines table "
                                   "leaves it out\n")

    def test_an_engine_is_found_by_its_curated_id_after_github_renames_it(self):
        """GitHub renamed the curated repo, and the README lists it under its new name, as the run finds it by its id
        (#44). Its row does too, and not the repo that took its old name."""
        engines = et.parse_engines([engine_entry("dev/engine")], {"dev/engine": 7})
        records = [saved_record("dev/engine", id=8), saved_record("new-owner/engine", id=7)]
        with contextlib.redirect_stderr(io.StringIO()) as log:
            lines = et.engine_table(engines, records)
        self.assertEqual(row_names(lines), ["new-owner/engine"])
        self.assertIn("| [new-owner/engine](https://github.com/new-owner/engine) | ", lines[4])
        self.assertEqual(log.getvalue(), "")
        # Without its id among the records, the repo with its old name isn't taken for it.
        with contextlib.redirect_stderr(io.StringIO()) as log:
            self.assertEqual(et.engine_table(engines, records[:1]), [])
        self.assertIn("::warning::The README doesn't list dev/engine", log.getvalue())

    def test_the_intro_names_each_approach_and_says_what_the_dash_means(self):
        intro = et.INTRO.lower()
        self.assertEqual([approach for approach in et.APPROACHES if f"*{approach.lower()}*" not in intro], [])
        self.assertIn("| Live trading |", et.HEADER)
        self.assertIn("a dash under live trading means the engine's pages don't say you can trade live with it",
                      intro)

    def test_without_an_engine_the_readme_lists_there_is_no_table(self):
        self.assertEqual(table([], [saved_record("dev/listed")])[0], [])
        self.assertEqual(table([engine_entry("dev/gone")], [saved_record("dev/listed")])[0], [])


class TestTheTableInTheReadme(unittest.TestCase):
    """Where the README has the table."""

    def test_the_table_opens_backtesting_above_its_entries(self):
        grouped = {
            "Research Frameworks": [saved_record("dev/framework")],
            "Backtesting": [saved_record("dev/engine"), saved_record("dev/library")],
        }
        engines = et.parse_engines([engine_entry("dev/framework"), engine_entry("dev/engine")])
        readme = ur.generate_readme(grouped, engines)
        section = readme.split("\n### Backtesting\n\n", 1)[1].split("\n## ", 1)[0]
        lines = et.engine_table(engines, [*grouped["Research Frameworks"], *grouped["Backtesting"]])
        self.assertEqual(row_names(lines), ["dev/engine", "dev/framework"])
        self.assertEqual(section, "\n".join([*lines, *map(ur.repo_to_markdown, grouped["Backtesting"]), ""]))
        self.assertEqual(readme.count(et.HEADER), 1)

    def test_without_engines_the_readme_has_no_table(self):
        grouped = {"Backtesting": [saved_record("dev/engine")]}
        self.assertNotIn(et.HEADER, ur.generate_readme(grouped))
        self.assertNotIn(et.INTRO, ur.generate_readme(grouped, []))
        # Nor does it without a Backtesting section, and the engines it would have had give no warning.
        with contextlib.redirect_stderr(io.StringIO()) as log:
            readme = ur.generate_readme({"Utilities": [saved_record("dev/engine")]},
                                        et.parse_engines([engine_entry("dev/engine")]))
        self.assertNotIn(et.HEADER, readme)
        self.assertEqual(log.getvalue(), "")


if __name__ == "__main__":
    unittest.main()
