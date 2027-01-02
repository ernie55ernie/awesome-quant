#!/usr/bin/env python3
"""
Test suite to verify that update_readme.py matches the intended Phase 1 behavior:
1. Ground-truth curated mappings override classification and promote cornerstone repos.
2. Blacklisted generic software libraries are strictly rejected.
3. Domain relevance validation filters out non-quant repositories (e.g. HR dashboards, generic dev tools).
4. Candidates to Review are completely purged from public README.md into internal artifacts.
5. README formatting, markdown links, and data integrity remain valid.
6. Hugging Face models and datasets need 5 likes or 500 downloads instead of GitHub's star and push
   thresholds, and one without a date scores as old (#33).
7. Word boundary matching prevents false-positive substring leaks (optional, global, methods, programming).
8. Timezone-naive datetimes are parsed safely without offset-naive/aware TypeError.
9. Sections are cut to CATEGORY_LIMIT by score (research papers to 50, Source Lists to 40, Market Microstructure to 3
   more than CATEGORY_LIMIT and Academic Resources to 1 more), Candidates to Review isn't cut, and curated repos and
   seed lists are never cut from a full section (#30, #51, #15).
10. Saved GitHub metadata is refreshed each run (saved candidates included): renames are followed,
    deleted repos are dropped, failed lookups keep the saved data, and a refresh where every lookup
    fails, or too many repos come back not found, stops the run (#24).
11. Each repository appears once across all categories, matched by GitHub id across renames, and
    seed lists always stay in Source Lists (#25).
12. A repo curated under an old name keeps its curated category on every run after a rename,
    with or without a token, and on a run whose lookups of its old name fail: its curated id, saved
    with its new name or found by a search or a seed list, ties the new name to its entry, and
    another repo under that name isn't treated as curated (#44).
13. GitHub REST requests wait out a rate limit and retry a bounded number of times, and fail at once
    on any other error, including a 403 that isn't a rate limit (#29).
14. A saved data file or the curated mappings that exist but can't be read, or have the wrong shape,
    stop the run before anything is written; missing files still load as empty, for a first run (#47).
15. Keyword rules and negative keywords match whole words in the repo name and description, not the
    owner's name, with hyphens and underscores read as spaces and Chinese characters as word breaks;
    every rule files a repo, specific rules come before general ones, and curated repos aren't
    rejected by negative keywords (#26).
16. Every curated repo loads and names a known section, and each name is curated once (#27).
17. Links in seed lists are looked up in bulk: repos with GraphQL, 50 to a query, and arXiv papers
    50 to a request, over https and 3 seconds apart, as arXiv's API terms ask. Saved papers and models
    aren't looked up again, and SSRN links are ignored (#28).
18. A seed list's README is read whatever its file is called, and one that can't be read is reported (#56).
19. Seed lists' arXiv links are read whether they go to a paper's abstract, PDF or HTML page (#36).
20. Seed lists' GitHub and Hugging Face links are read up to the end of the name, and GitHub pages
    that aren't repos are skipped (#36).
21. Papers pinned in data/pinned_papers.txt are never cut from Research Papers & Articles, and the seed
    pass looks up the ones that aren't saved, even when no list links them (#58). Without a token, a run that
    searches looks them up on their own. Each pinned paper that isn't listed is reported, after a run with
    --skip-search too (#61).
22. data/pinned_papers.txt names each pinned paper once, by an arXiv id (#58).
23. A failed Google Scholar search is logged with the SerpApi key hidden, as given and as URL-encoded, and
    an error page is cut to 200 characters after the key is hidden (#32).
24. Each run's Google Scholar results replace the last run's, 10 at most, each keyword's best first. Links
    already listed, and results without a link, are skipped. They're saved with the date they were found,
    stay while later searches find nothing, and are dropped 30 days after they were found. A pinned or
    linked paper saved as a Scholar result is looked up and listed as an arXiv paper in its place, so
    replacing the Scholar results doesn't drop it (#32). Without a token, a pinned one still is (#61).
25. In a run that searches, saved Hugging Face models and datasets are looked up again before they're held
    to 5 likes or 500 downloads, as the ones the day's searches and seed lists find are. A model's date and
    task are asked for, and its task is labeled, not given as its description: each listed entry is
    described by the first paragraph of prose in its card. Of the copies of a model or dataset uploaded
    by other owners, the best-scored is kept. A run without search asks nothing of Hugging Face (#33).
    Markup a card writes with entities is dropped like the rest, only the first 32,768 characters after a
    card's YAML header are read, and likes that fall to 0 are saved as 0.
26. A repo is filed under the section its name, description and topics score highest for, and a tie goes to
    the section listed first. A keyword in a list counts less than one outside it, and an asset class in a
    list of three or more counts nothing. A topic adds to a section the text names, but topics file a repo by
    themselves only when two name the same section. Generic words decide only when nothing else does, and a
    list goes to Source Lists whatever it lists. Each keyword files a repo by itself. Topics are looked up with
    the rest of a repo's metadata, and saved (#51).
27. A section with no entries is left out of the README, along with its link in the contents (#34).
28. The repos the TCA searches find pass the domain check and are filed under Market Microstructure, which took in
    TCA's section (#15), and tcapy and ArcticDB are curated. Every section with searches has a rule (#67).
    ArcticDB's topics now pass the domain check, but no rule files it (#70).
29. The repos that #69's new searches find pass the domain check and are filed under the sections of
    the queries that find them, each query with its star threshold. gauss314/defi, which the rules file under
    Crypto Quant, is curated, "non-options" isn't read as options, NetFPGA is read as FPGA, and two trading
    apps the FX search finds and a spam bot the "crypto quant" search finds are blacklisted (#69).
30. The domain check reads "_" as a space, as the section rules do, so it keeps repos like 0burak/imperial_hft,
    and the curated lookup keeps the real name (#73).
31. The domain check reads a repo's topics, with "-" read as a space. A topic counts if any of its finance
    keywords isn't one of the four too broad for a topic: finance, broker, econometrics and causal inference. A
    finance topic also lets an awesome list in (#70).
32. A saved repo whose name GitHub now gives to another repo is looked up by its saved id: it's refreshed under its
    new name, and on that run a curated one keeps its section. It's dropped if no repo has that id any more, and
    kept as saved if the lookup by id fails (#44).
33. A curated entry can give its repo's id. The refresh checks it on every run, as it checks a saved id, and it
    wins over a saved id for the same name, so a curated repo keeps its section after another repo takes its old
    name. No pass lists another repo under a curated name in its place, a seed list curated with its id isn't read
    when another repo has its name, and the run warns about both. It also warns when it follows a curated id to a
    repo under another name, as it would a mistyped id. Every curated entry has an id, each id loads and is the id
    of the repo saved under that name, and every seed list is curated under Source Lists with its id (#44).
34. The script runs as the daily workflow runs it, `python scripts/update_readme.py`, which puts the script's folder
    on the import path instead of the repo root that scripts.github_metadata is imported from (#45).
35. The run uses the repo's README.md, data files and api_keys.json whatever folder it starts in. A key in the
    environment wins over one in api_keys.json, which is read the first time a key isn't in the environment, so
    importing update_readme.py reads no keys (#37).
36. A paper's entry gives its first author, year and first sentence, cut to 150 characters. The saved description
    keeps every author and the start of the abstract, or Google Scholar's publication details and snippet (#35).
37. The README says it's generated, in a comment above its title and in its Contribution Guidelines, which link
    CONTRIBUTING.md and the curated mappings. CONTRIBUTING.md's example entry passes the curated checks, no curated
    entry has its id, and each id is curated once. The License sections of both dedicate the list to the public
    domain under CC0-1.0 and put the code in scripts/ under the MIT License, linking each license's file, and say the
    quoted descriptions belong to their authors. Each license file holds the license its link names, and each file
    the README or the guide links exists (#40).
38. Each entry keeps the seed lists that link it, however the run found it: a saved repo, one the searches found
    first, and one renamed since count a list's link too. A GitHub repo's score gains SEED_LIST_BOOST for each list,
    up to SEED_LISTS_COUNTED lists, so a repo that two lists link ranks above one that one list links. A list the run
    can't read keeps what the last run saved for it, and one that isn't a seed list any more counts for nothing.
    The lists are saved with listed entries and candidates (#42).
39. An entry names its repo's license, says "no license" for a repo without one, and "custom license" for one
    GitHub can't match to a standard license, and the README says what the two mean. A section's places go to
    repos that aren't stale first: a GitHub repo nobody has pushed to for STALE_AFTER_DAYS, which fewer than
    STALE_SEED_LISTS seed lists link and which isn't curated, keeps its place only if no other repo can take it.
    One that would have been listed but loses its place goes to Candidates to Review, whose log names the section
    it would be in (#42).
40. An entry quotes its repo's or model's description without emoji or emoji shortcodes, and gives one longer than
    DESCRIPTION_LIMIT characters as its whole sentences that fit, or its first sentence cut at a word. The saved
    data keeps the whole description (#42).
41. A model or dataset that Hugging Face's search finds must pass the domain check, as a GitHub repo must: by its id
    when the search finds it, before its card is read, and by its id and its card's summary once it's saved, so a
    run drops a saved one that fails without waiting for its keyword's next search. The search matches a keyword
    inside longer words, so "SABR model" found a text-to-image model of a singer. A seed list's links, and curated
    entries, don't have to pass (#15).
42. The README groups its sections under the seven pillars of #15, in PILLARS's order, with each section's heading
    a level below its pillar's, and its contents list nests each section under its pillar. Every public section is
    in exactly one pillar, so each is listed once, with the entries it had before, and keeps its heading text, and so
    its link. A pillar with no section left is left out, as an empty section is (#34), and a section that no pillar
    lists is an error, so it can't drop out of the README with its entries (#15).
43. Transaction Cost Analysis (TCA) & Market Impact is merged into Market Microstructure, the first of Phase 3's
    merges of small sections: it's no longer a section, Market Microstructure runs its two searches as they were and
    files what they find, and the README keeps the 3 places TCA's entries filled, so Market Microstructure has 3
    more than CATEGORY_LIMIT (#15).
44. Interview / Learning is merged into Academic Resources, the second of Phase 3's merges: it's no longer a section,
    Academic Resources' rule has its keywords, its one entry, LLMQuant/quant-wiki, is curated there, and the README
    keeps the place that entry filled, so Academic Resources has 1 more than CATEGORY_LIMIT (#15).
45. The README's language badges link to LANGUAGES.md, a page of the README's GitHub repos under the main language
    GitHub gives each, except the awesome lists in Source Lists. The run writes the page with the README, the daily
    job commits every file a run writes, and CONTRIBUTING.md names each as a file not to edit. Both workflows and the
    guide's command run every test module, as the new test_language_page.py needs (#15).
46. Backtesting opens with a table that compares leading engines: how each runs a backtest, vectorized,
    event-driven or tick and order book, what its strategies are written in, and whether it trades live, each claim
    linked to its source. The claims are in data/backtesting_engines.json, which the run reads before its searches
    and, like the other data files, stops on if it can't use it, before writing anything (#15, #47). An engine is
    found by its curated id, so it keeps its row when GitHub renames its repo, as its entry does (#44).
47. The README lists each cornerstone repo, such as QuantConnect/Lean. The daily job runs the tests before it
    commits, so each is found by the id of its curated entry, as the run finds it, and must be listed under the name
    it's saved under: a rename upstream doesn't stop the update. One that isn't curated with an id, or whose id no
    saved repo has, is missing (#44, #96).
48. Two repos that every other filter lets through are blacklisted: this list itself, which the rules file under
    Source Lists, and stephengineer/Trade-Study-Execution-and-Analysis, a website for engineering trade studies
    that "Execution" in its name files under Execution and HFT. The list is blacklisted by its GitHub id too, so a
    rename or a transfer doesn't bring it back.
49. Ten repos that no section rule files, each with over 1,000 stars, were judged by hand: four are curated, and six
    are blacklisted, so they leave Candidates to Review (#15).

The GitHub lookups the run makes are tested on their own in test_github_metadata.py: the metadata refresh, with
the lookups by saved or curated id (items 10, 26, 32 and 33), and GitHub REST requests' rate limits (item 13).

The classification is tested on its own in test_classify.py: the keyword rules (item 15), the section scores
(item 26) with the names and phrases read as what they mean (item 29) and the repos the TCA searches find
(item 28), and the domain check's reading of "_", of topics and of Hugging Face entries (items 30, 31 and 41). The
tests here check the rules with the run's curated mappings, searches and filters.

Papers' entries are tested on their own in test_papers.py: the authors, year and first sentence read from the saved
descriptions (item 36). The tests here check the entries of papers made from arXiv's and Scholar's answers.

The language page is tested on its own in test_language_page.py: the order of its languages and repos, its anchors,
the README's badges and where each link leads (item 45). The tests here check that the run writes the page and the
daily job commits it.

The engines table is tested on its own in test_engine_table.py: the repo's engines, what the file must hold, the
table's rows and its place in the README (item 46). The tests here check that the run reads the file first, puts
the table in the README, keeps a renamed engine's row, and stops on a file it can't use.
"""

import base64
import contextlib
import io
import itertools
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest
import datetime as dt
from pathlib import Path
from unittest import mock

# Add repo root to sys.path
_repo_root = Path(__file__).resolve().parent.parent
if str(_repo_root) not in sys.path:
    sys.path.insert(0, str(_repo_root))

# Auto-detect local .venv site-packages if available
_venv_lib = _repo_root / ".venv" / "lib"
if _venv_lib.exists():
    for _p in _venv_lib.glob("python*/site-packages"):
        if _p.is_dir() and str(_p) not in sys.path:
            sys.path.insert(0, str(_p))

import scripts.classify as cl
import scripts.engine_table as et
import scripts.github_metadata as gm
import scripts.text_utils as tu
import scripts.update_readme as ur
from scripts.test_engine_table import engine_entry
from scripts.test_github_metadata import (
    RECENT_PUSH, FakeGraphQL, FakeRestById, UnexpectedCall, api_response, gql_node, rest_repo, saved_record,
)

# The repo's files, by their names in update_readme.py, as they are before any test points a name at a temporary file.
REPO_FILES = {name: value for name, value in vars(ur).items() if name.endswith("_PATH") and isinstance(value, Path)}


def local_links(markdown):
    """The targets of the markdown's links to files in the repo: not the ones to a URL or a heading."""
    return [target for target in re.findall(r"\]\(([^)\s]+)\)", markdown)
            if not re.match(r"[a-z][a-z0-9+.-]*:|#", target)]


def missing_cornerstones(names, readme, curated_ids, records):
    """The named cornerstones that the README doesn't list. Each is found by the id of its curated entry among the
    saved records, and the README must link it under the name it's saved under, ignoring case. GitHub keeps a repo's
    id when it renames or transfers the repo, and the run then lists the repo under its new name, while its curated
    entry keeps the old one (#44). One that isn't curated with an id, or whose id no saved record has, is missing
    (#96)."""
    saved_names = {record["id"]: record["full_name"] for record in records if gm.github_id_key(record)}
    readme = readme.lower()
    missing = []
    for name in names:
        saved_name = saved_names.get(curated_ids.get(name.lower()))
        if not saved_name or f"[{saved_name.lower()}]" not in readme:
            missing.append(name)
    return missing


def wrong_curated_ids(curated_ids, records):
    """The curated names whose curated id isn't the id of a repo saved under the name, where one is saved, each with
    the curated id and the ids saved under the name. Not a record kept only for another lookup
    ("saved_under_taken_name"), whose name was another repo's when it was kept: the curated repo's, or the curated
    repo's old one (#44)."""
    saved_ids = {}
    for record in records:
        if gm.github_id_key(record) and not record.get("saved_under_taken_name"):
            saved_ids.setdefault(record["full_name"].strip().lower(), set()).add(record["id"])
    return {name: {"curated": repo_id, "saved": sorted(saved_ids[name])} for name, repo_id in curated_ids.items()
            if name in saved_ids and repo_id not in saved_ids[name]}


class TestUpdateReadme(unittest.TestCase):

    def setUp(self):
        self.cat_map, self.seed_meta, self.curated_ids = ur.load_curated_mappings()

    def test_curated_mappings_loaded(self):
        """Verify that curated mappings include cornerstone repositories and aliases."""
        self.assertGreater(len(self.cat_map), 50)
        
        # Cornerstone repos check
        self.assertEqual(self.cat_map.get("quantconnect/lean"), "Backtesting")
        self.assertEqual(self.cat_map.get("vnpy/vnpy"), "Research Frameworks")
        self.assertEqual(self.cat_map.get("nautechsystems/nautilus_trader"), "Execution and HFT")
        self.assertEqual(self.cat_map.get("virattt/ai-hedge-fund"), "LLM / AI Agents for Finance")
        self.assertEqual(self.cat_map.get("akfamily/akshare"), "Data and Feeds")
        self.assertEqual(self.cat_map.get("quantopian/zipline"), "Backtesting")
        self.assertEqual(self.cat_map.get("nkaz001/hftbacktest"), "Execution and HFT")
        self.assertEqual(self.cat_map.get("pyportfolio/pyportfolioopt"), "Portfolio Optimization")

    def test_curated_categories_are_known_sections(self):
        """Every curated repo loads and names a known section: a misspelt one would add a section of its own (#27)."""
        entries = json.loads(ur.CURATED_MAPPINGS_PATH.read_text(encoding="utf-8"))
        self.assertEqual(sorted(name for name in entries if name.strip().lower() not in self.cat_map), [])
        unknown = {name: category for name, category in self.cat_map.items() if category not in ur.CATEGORIES}
        self.assertEqual(unknown, {})

    def test_each_name_is_curated_once(self):
        """Each name is curated once: names are compared in lower case, and a second entry would silently win (#27)."""
        pairs = json.loads(ur.CURATED_MAPPINGS_PATH.read_text(encoding="utf-8"), object_pairs_hook=list)
        names = [name.strip().lower() for name, _ in pairs]
        self.assertEqual(sorted({name for name in names if names.count(name) > 1}), [])

    def test_each_id_is_curated_once(self):
        """Each repo id is curated once: an entry copied from another that kept its id would leave its own repo out,
        with only a warning in the run's log (#40)."""
        ids = list(self.curated_ids.values())
        self.assertEqual(sorted({repo_id for repo_id in ids if ids.count(repo_id) > 1}), [])

    def test_every_curated_id_loads(self):
        """Every id in the curated file loads: one that isn't a positive whole number is ignored (#44)."""
        entries = json.loads(ur.CURATED_MAPPINGS_PATH.read_text(encoding="utf-8"))
        ignored = [name for name, entry in entries.items()
                   if "id" in entry and name.strip().lower() not in self.curated_ids]
        self.assertEqual(ignored, [])

    def test_every_curated_entry_has_an_id(self):
        """Every curated entry gives its repo's id (`gh api repos/OWNER/NAME --jq .id`). Without one, a repo that takes
        the curated name can be listed in the curated repo's place, with the curated treatment (#44). The run accepts
        an entry without an id, so this test is what keeps every entry tied to its repo; the test above checks that
        each id loads."""
        entries = json.loads(ur.CURATED_MAPPINGS_PATH.read_text(encoding="utf-8"))
        without_id = [name for name, entry in entries.items() if not isinstance(entry, dict) or "id" not in entry]
        self.assertEqual(without_id, [])

    def test_curated_ids_are_the_ids_of_the_repos_saved_under_their_names(self):
        """Each curated id is the id of the repo saved under the curated name, where one is saved. A mistyped id would
        be looked up in place of the curated repo, and the repo itself left out. No pass lists another repo under a
        curated name that has an id, so the data a run writes passes too: the daily job runs these tests before it
        commits. A record of another repo can be saved under the name, kept in Candidates to Review so the next run
        looks it up again, as after an entry is renamed to a name another repo left. It's saved with its mark, and isn't
        counted: the curated repo may have left the name since (#44)."""
        records = [record for path in (ur.DATA_PATH, ur.CANDIDATES_JSON_PATH) for record in ur.load_saved_records(path)]
        self.assertEqual(wrong_curated_ids(self.curated_ids, records), {})

    def test_every_seed_list_is_curated_under_source_lists_with_its_id(self):
        """Every seed list has a curated entry under Source Lists, with its id, under the name data/seed_sources.txt
        gives it. The seed pass checks that id before it reads a list, so a repo that took a list's name isn't listed
        or read in its place (#44)."""
        uncovered = sorted(name for name in ur.load_seed_repo_names()
                           if self.cat_map.get(name) != "Source Lists" or name not in self.curated_ids)
        self.assertEqual(uncovered, [])

    def test_curated_ids_load_and_one_that_isnt_a_repo_id_is_ignored(self):
        """A curated id loads under the entry's lower-case name. One that isn't a positive whole number is ignored,
        with a warning that names the entry, and the entry still loads (#44)."""
        bad_ids = ["101", True, 0, -5, 1.5]
        entries = {
            "Owner/Engine": {"category": "Backtesting", "id": 101},
            "owner/no-id": {"category": "Backtesting"},
            "owner/null-id": {"category": "Backtesting", "id": None},
            "owner/plain": "Backtesting",
            **{f"owner/bad-{i}": {"category": "Backtesting", "id": bad} for i, bad in enumerate(bad_ids)},
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "curated_mappings.json"
            path.write_text(json.dumps(entries), encoding="utf-8")
            with mock.patch.object(ur, "CURATED_MAPPINGS_PATH", path), contextlib.redirect_stderr(io.StringIO()) as log:
                categories, _, ids = ur.load_curated_mappings()
        self.assertEqual(ids, {"owner/engine": 101})
        self.assertEqual(sorted(categories), sorted(name.lower() for name in entries))
        warnings = [line for line in log.getvalue().splitlines() if line.startswith("::warning::")]
        self.assertEqual(len(warnings), len(bad_ids))
        for i, bad in enumerate(bad_ids):
            self.assertIn(f"owner/bad-{i} has the id {bad!r}, which isn't a GitHub repo id", warnings[i])

    def test_pinned_papers_are_read_one_id_a_line(self):
        """Pinned papers are read one arXiv id per line, without comments, and another line is reported (#58)."""
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "pinned_papers.txt"
            path.write_text("# Never cut\n\n2303.17564  # BloombergGPT\n  0907.4290\nBloombergGPT\n2412.20138v2\n",
                            encoding="utf-8")
            with mock.patch.object(ur, "PINNED_PAPERS_PATH", path), contextlib.redirect_stderr(io.StringIO()) as log:
                self.assertEqual(ur.load_pinned_papers(), ["2303.17564", "0907.4290"])
            self.assertIn(f"Skipping line 5 of {path}: 'BloombergGPT' isn't an arXiv id", log.getvalue())
            self.assertIn(f"Skipping line 6 of {path}: '2412.20138v2' isn't an arXiv id", log.getvalue())
            with mock.patch.object(ur, "PINNED_PAPERS_PATH", Path(tmp) / "missing.txt"):
                self.assertEqual(ur.load_pinned_papers(), [])

    def test_each_pinned_paper_is_an_arxiv_id_pinned_once(self):
        """Each pinned paper is named once, by an arXiv id: a line that isn't one would be skipped (#58)."""
        lines = ur.PINNED_PAPERS_PATH.read_text(encoding="utf-8").splitlines()
        entries = [entry for entry in (line.split("#", 1)[0].strip() for line in lines) if entry]
        with contextlib.redirect_stderr(io.StringIO()) as log:
            self.assertEqual(ur.load_pinned_papers(), entries)
        self.assertEqual(log.getvalue(), "")
        self.assertEqual(sorted({entry for entry in entries if entries.count(entry) > 1}), [])

    def test_blacklist_filter(self):
        """Verify that general-purpose software and ML libraries are rejected."""
        blacklisted_examples = [
            {"full_name": "pytorch/pytorch", "description": "Tensors and Dynamic neural networks", "stars": 100000},
            {"full_name": "tensorflow/tensorflow", "description": "An Open Source Machine Learning Framework", "stars": 190000},
            {"full_name": "numpy/numpy", "description": "Fundamental package for scientific computing", "stars": 30000},
            {"full_name": "pandas-dev/pandas", "description": "Flexible data analysis library", "stars": 49000},
            {"full_name": "duckdb/duckdb", "description": "Analytical in-process SQL database", "stars": 40000},
            {"full_name": "pola-rs/polars", "description": "Fast Query Engine for DataFrames", "stars": 38000},
            {"full_name": "sindresorhus/awesome", "description": "Awesome lists about all kinds of topics", "stars": 470000},
            {"full_name": "vinta/awesome-python", "description": "An opinionated list of Python frameworks", "stars": 300000},
            {"full_name": "gocolly/colly", "description": "Elegant Scraper and Crawler Framework", "stars": 25000},
            {"full_name": "iohao/ionet", "description": "A Java distributed server framework based on Aeron", "stars": 200},
        ]
        
        for repo in blacklisted_examples:
            self.assertTrue(ur.is_bad_repo(repo, self.cat_map), f"Repo {repo['full_name']} should have been rejected!")

    def test_trading_apps_the_fx_search_finds_are_blacklisted(self):
        """The "fx trading" search finds these two, and the other filters let them through, but they're trading
        apps with no quant research in them: a real-time trading showcase that's no longer maintained, and a
        workshop exercise (#69)."""
        found = [
            ("AdaptiveConsulting/ReactiveTraderCloud",
             "Real-time FX trading showcase by Adaptive. THIS REPO IS NO LONGER MAINTAINED.", 1856,
             ["credit", "finance", "finsemble", "fx", "openfin", "pwa", "react", "real-time", "rxjs", "typescript"]),
            ("webtoknow/fx-trading-app", "Forex Trading Application workshop", 39,
             ["angular", "exercise", "java", "workshop"]),
        ]
        for full_name, description, stars, topics in found:
            repo = {"full_name": full_name, "description": description, "stargazers_count": stars, "topics": topics}
            with self.subTest(repo=full_name):
                self.assertTrue(ur.is_bad_repo(repo))

    def test_a_spam_bot_the_crypto_quant_search_finds_is_blacklisted(self):
        """The "crypto quant" search finds this bot, and the other filters let it through, but its description is
        a Telegram link followed by "binance trading bot" eleven times (#69)."""
        description = ("https://t.me/ubuntuph Automated cex option futures spot algorithm crypto quant binance bitget "
                       "bybit kucoin trading bot" + " binance trading bot" * 11 + " binance bot")
        repo = {"full_name": "yeahrb/CEX-Option-Futures-Crypto-Quant-Algorithm-Trading-Bot",
                "description": description, "stargazers_count": 497,
                "topics": ["binance", "binancetrading", "bitget", "bot", "bybit", "cex", "crypto", "cryptocurrency",
                           "futures", "futures-trading", "kucoin", "option", "quant", "stock", "trading",
                           "trading-algorithm", "trading-algorithms-bot", "trading-strategy"]}
        self.assertTrue(ur.is_bad_repo(repo))

    def test_this_list_and_a_trade_study_website_are_blacklisted(self):
        """Every other filter lets these two through, so the README listed them: this list itself, which the rules
        file under Source Lists, and a website for engineering trade studies, which "Execution" in its name files
        under Execution and HFT. Only the blacklist keeps them out."""
        now = dt.datetime.now(dt.timezone.utc)
        found = [
            ("ernie55ernie/awesome-quant",
             "Awesome list of quantitative research, systematic trading, market microstructure, and ML-for-trading "
             "resources.", 50, 1),
            ("stephengineer/Trade-Study-Execution-and-Analysis",
             ":moneybag: Designed a website to conduct and store trade studies using Vue.js, HTML, CSS, and "
             "JavaScript. Created algorithms with Analytical Hierarchy Process and analyzed subsequently data to "
             "identify trends using Java and MatLab.", 39, 7 * 365),
        ]
        for full_name, description, stars, days_since_push in found:
            pushed_at = (now - dt.timedelta(days=days_since_push)).strftime("%Y-%m-%dT%H:%M:%SZ")
            repo = {"full_name": full_name, "description": description, "stargazers_count": stars, "topics": [],
                    "pushed_at": pushed_at}
            with self.subTest(repo=full_name):
                self.assertTrue(ur.is_bad_repo(repo, self.cat_map, self.curated_ids))
                without_it = ur.BLACKLISTED_REPOS - {full_name.lower()}
                with mock.patch.object(ur, "BLACKLISTED_REPOS", without_it):
                    self.assertFalse(ur.is_bad_repo(repo, self.cat_map, self.curated_ids))

    def test_candidates_judged_and_left_out_are_blacklisted(self):
        """No section rule files these six, and every other filter lets them through, so each run would put them in
        Candidates to Review again. They were judged by hand and left out, and the blacklist gives each one's reason
        (#15)."""
        judged = [
            ("sngyai/Sequoia-X", "A股自动选股系统 — 多种技术形态自动扫描，收盘后自动运行并推送飞书", 9725,
             ["ta-lib", "python", "turtle-trade", "a-shares", "pandas", "akshare", "baostock", "stock-screening",
              "trading", "tickflow"]),
            ("timercrack/trader", "期货自动交易", 8517, ["trade", "ctp", "algorithm", "futures", "stock", "quant"]),
            ("axiaoxin-com/investool",
             "Golang实现财报分析、个股基本面检测、基本面选股、4433法则基金筛选与检测、基金持仓相似度、股票选基、基金经理筛选",
             2310, ["stock", "eastmoney", "fund"]),
            ("ranaroussi/qtpylib", "QTPyLib, Pythonic Algorithmic Trading ", 2268,
             ["algotrading", "quantitative-finance", "interactivebrokers", "backtester", "algo-trading",
              "interactive-brokers", "algorithmic-trading"]),
            ("QuantFans/quantdigger", "基于python的量化交易平台", 1843, []),
            ("sinall/StrategyEase-Python-SDK", "策略易（StrategyEase）Python SDK，策略自动化交易 API 及量化平台。", 1250,
             ["quant", "trade"]),
        ]
        pushed_at = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
        for full_name, description, stars, topics in judged:
            repo = {"full_name": full_name, "description": description, "stargazers_count": stars, "topics": topics,
                    "pushed_at": pushed_at}
            with self.subTest(repo=full_name):
                self.assertTrue(ur.is_bad_repo(repo, self.cat_map, self.curated_ids))
                without_it = ur.BLACKLISTED_REPOS - {full_name.lower()}
                with mock.patch.object(ur, "BLACKLISTED_REPOS", without_it):
                    self.assertFalse(ur.is_bad_repo(repo, self.cat_map, self.curated_ids))

    def test_this_list_is_blacklisted_by_its_id_under_any_name(self):
        """A rename or a transfer changes this list's name but not its GitHub id, and a search that finds it then
        finds it under the new name, which the blacklist of names doesn't hold. Its id keeps it out."""
        pushed_at = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
        for full_name in ("ernie55ernie/awesome-quant-research", "another-owner/awesome-quant"):
            repo = {"id": 1249219853, "full_name": full_name, "html_url": f"https://github.com/{full_name}",
                    "description": "Awesome list of quantitative research, systematic trading, market "
                                   "microstructure, and ML-for-trading resources.",
                    "stargazers_count": 50, "topics": [], "pushed_at": pushed_at}
            with self.subTest(repo=full_name):
                self.assertTrue(ur.is_bad_repo(repo, self.cat_map, self.curated_ids))
                with mock.patch.object(ur, "BLACKLISTED_REPO_IDS", set()):
                    self.assertFalse(ur.is_bad_repo(repo, self.cat_map, self.curated_ids))

    def test_domain_relevance_and_false_positives(self):
        """Verify domain validation rejects HR dashboards and non-financial developer projects."""
        false_positives = [
            {
                "full_name": "Pandey-Adarsh/HR-Analytics-PowerBI",
                "description": "HR Data Analytics portfolio project on a dataset of 80K records that deals with HR KPIs like Performance tracking, attrition rate.",
                "stars": 50,
            },
            {
                "full_name": "some-user/resume-portfolio",
                "description": "My developer portfolio project showcasing web development skills.",
                "stars": 100,
            },
            {
                "full_name": "gambler/guaranteed-profit-bot",
                "description": "Binary options martingale bot with guaranteed profit",
                "stars": 50,
            },
            {
                "full_name": "generic-dev/json-parser",
                "description": "A blazing fast JSON parser written in Rust for web servers.",
                "stars": 500,
            },
        ]
        
        for repo in false_positives:
            self.assertTrue(ur.is_bad_repo(repo, self.cat_map), f"Repo {repo['full_name']} should have been rejected!")
            
        valid_quant = [
            {"full_name": "quant-dev/lob-toxicity", "description": "Limit order book toxicity metric calculation in high frequency trading", "stars": 150},
            {"full_name": "quant-firm/backtest-py", "description": "Vectorized backtesting engine for equity stat arb strategies", "stars": 250},
            {"full_name": "china-quant/ctp-gateway", "description": "基于上期所CTP接口的期货量化交易网关", "stars": 300},
        ]
        for repo in valid_quant:
            self.assertFalse(ur.is_bad_repo(repo, self.cat_map), f"Valid repo {repo['full_name']} should have passed domain check!")

    def test_word_boundaries_quant_keywords(self):
        """Verify word boundaries prevent substring matching leaks on eth, amm, lob, option, etc."""
        leak_cases = [
            "A fast JSON parser written in Rust with optional features and global configuration",
            "An async networking library with clean methods for python programming",
            "A variant prefix factory refactoring tool",
        ]
        for text in leak_cases:
            dummy_repo = {"full_name": "dev/utility", "description": text}
            self.assertFalse(ur.is_domain_relevant(dummy_repo, self.cat_map), f"Leak case matched: {text}")

        real_quant_cases = [
            "A fast limit order book and LOB execution engine for high-frequency trading",
            "Deploying a market making bot for BTC and ETH on Binance",
            "Options implied volatility surface modeling and pricing",
            "Multi-factor risk model and portfolio variance estimation",
        ]
        for text in real_quant_cases:
            dummy_repo = {"full_name": "quant/engine", "description": text}
            self.assertTrue(ur.is_domain_relevant(dummy_repo, self.cat_map), f"Real quant case failed: {text}")

    def test_negative_keywords_match_whole_words_and_yield_to_curated_repos(self):
        def repo(full_name, description):
            return {"full_name": full_name, "description": description, "stars": 100}

        self.assertFalse(ur.is_bad_repo(repo("quant-dev/pumpkin-futures", "Seasonal spreads in pumpkin futures"), {}))
        self.assertFalse(ur.is_bad_repo(repo("casino-labs/heston-pricer", "Option pricing with the Heston model"), {}))
        self.assertTrue(ur.is_bad_repo(repo("quant-dev/signal-bot", "Binary-options signals for Telegram"), {}))
        # A phrase can run from the name into the description: a telegram signal bot
        self.assertTrue(ur.is_bad_repo(repo("quant-dev/crypto-telegram", "Signal bot for Binance futures"), {}))
        # "Binance pump trading signals": an English keyword next to Chinese characters
        self.assertTrue(ur.is_bad_repo(repo("quant-dev/signals", "币安pump交易信号"), {}))
        detector = repo("quant-dev/pump-detector", "Detects pump-and-dump schemes in crypto markets")
        self.assertTrue(ur.is_bad_repo(detector, {}))
        self.assertFalse(ur.is_bad_repo(detector, {"quant-dev/pump-detector": "Crypto Quant"}))

    def test_huggingface_needs_likes_or_downloads(self):
        """Hugging Face models and datasets need 5 likes or 500 downloads, not GitHub's stars and pushes (#33)."""
        def item(kind, likes, downloads):
            # No date and no description, which GitHub's checks would hold against a repo.
            return {"type": kind, "source": "huggingface", "full_name": "user/fin-item",
                    "stargazers_count": likes, "downloads": downloads}

        for kind in ("huggingface", "huggingface_dataset"):
            self.assertTrue(ur.is_bad_repo(item(kind, 4, 499), self.cat_map))
            self.assertTrue(ur.is_bad_repo(item(kind, None, None), self.cat_map))
            self.assertFalse(ur.is_bad_repo(item(kind, 5, 0), self.cat_map))
            self.assertFalse(ur.is_bad_repo(item(kind, 0, 500), self.cat_map))
            self.assertEqual(ur.classify_repo(item(kind, 5, 0), self.cat_map), "AI Models & Datasets")
        # Curated, one is kept below the minimum, as a curated repo is kept below GitHub's.
        self.assertFalse(ur.is_bad_repo(item("huggingface", 0, 0), {"user/fin-item": "AI Models & Datasets"}))

    def test_huggingface_search_results_must_pass_the_domain_check(self):
        """A model or dataset that Hugging Face's search finds must pass the domain check too. It's read from the id
        when the search finds it, and from the id and the card's summary once it's saved. The search matches a
        keyword inside longer words, so "SABR model" found a text-to-image model of a singer, and a saved result
        stayed listed until its keyword's next search, 30 days later. Links from seed lists don't have to pass, nor
        does a curated entry (#15)."""
        def entry(hf_id, description="", is_dataset=False, **extra):
            return {"type": "huggingface_dataset" if is_dataset else "huggingface", "source": "huggingface",
                    "full_name": hf_id, "description": description, "stargazers_count": 12, "downloads": 105, **extra}

        singer = entry("mmaluchnick/sabrina-carpenter-flux-model", pipeline_tag="text-to-image")
        found = dict(singer, search_keyword="SABR model")
        self.assertTrue(ur.is_bad_repo(found, self.cat_map))
        saved = dict(found, description="You should use sabrina to trigger the image generation.")
        self.assertTrue(ur.is_bad_repo(saved, self.cat_map))
        # Without a search keyword, as the seed pass finds a list's link and as a seed list's link is saved
        self.assertFalse(ur.is_bad_repo(singer, self.cat_map))
        self.assertFalse(ur.is_bad_repo(dict(singer, seed_sources=["someone/awesome-quant"]), self.cat_map))
        self.assertFalse(ur.is_bad_repo(found, {"mmaluchnick/sabrina-carpenter-flux-model": "AI Models & Datasets"}))
        # Search results listed on 2026-12-13, whose ids name finance terms, "_" read as a space
        for hf_id, keyword in (("VedantPadwal/quantitative-finance-reasoning", "quantitative finance"),
                               ("ParallelLLC/algorithmic_trading", "algorithmic trading"),
                               ("BlockDB/MEV-Arbitrage-Paths-Ethereum-And-EVM-Cryptocurrency-Data", "Ethereum MEV")):
            with self.subTest(hf_id=hf_id):
                self.assertFalse(ur.is_bad_repo(entry(hf_id, search_keyword=keyword), self.cat_map))
        # An id that names no finance term passes once its saved card's summary names one
        benchmark = entry("ByteSeedXpert/FinSearchComp", is_dataset=True, search_keyword="financial search")
        self.assertTrue(ur.is_bad_repo(benchmark, self.cat_map))
        summary = "A benchmark for evaluating financial search and reasoning capabilities of LLM-based agents."
        self.assertFalse(ur.is_bad_repo(dict(benchmark, description=summary), self.cat_map))
        # The likes and downloads come first
        self.assertTrue(ur.is_bad_repo(dict(entry("quant/finance-data", search_keyword="finance"),
                                            stargazers_count=4, downloads=499), self.cat_map))

    def test_huggingface_entry_without_a_date_scores_as_old(self):
        """A Hugging Face entry without a date gets no recency score, not the full one (#33)."""
        undated = {"type": "huggingface", "source": "huggingface", "stargazers_count": 10, "downloads": 1000}
        self.assertEqual(ur.repo_score(undated), 1000 * 0.1 + 10 * 2.0)
        self.assertGreater(ur.repo_score(dict(undated, pushed_at=RECENT_PUSH)), ur.repo_score(undated) + 190)

    def test_each_seed_list_that_links_a_repo_adds_to_its_score_up_to_a_cap(self):
        """A GitHub repo's score gains SEED_LIST_BOOST for each seed list that links it, counting at most
        SEED_LISTS_COUNTED lists. Papers and models are scored without the lists (#42)."""
        def gains(record):
            base = ur.repo_score(dict(record, seed_sources=[]))
            return [round(ur.repo_score(dict(record, seed_sources=[f"seed/{n}" for n in range(count)])) - base, 6)
                    for count in range(ur.SEED_LISTS_COUNTED + 3)]

        cap = ur.SEED_LISTS_COUNTED
        self.assertGreater(cap, 1)
        self.assertEqual(gains(saved_record("x/y")), [ur.SEED_LIST_BOOST * min(count, cap) for count in range(cap + 3)])
        paper = {"type": "paper", "source": "arxiv", "full_name": "Paper", "html_url": ur.arxiv_url("2401.00001"),
                 "pushed_at": RECENT_PUSH}
        for record in (paper, saved_hf_record("org/model", 10, 1000)):
            self.assertEqual(set(gains(record)), {0.0})

    def test_classification_and_candidates(self):
        """Verify category rules and candidate triage fallback."""
        self.assertEqual(ur.classify_repo({"full_name": "QuantConnect/Lean", "description": "any"}, self.cat_map), "Backtesting")
        self.assertEqual(ur.classify_repo({"full_name": "vnpy/vnpy", "description": "any"}, self.cat_map), "Research Frameworks")
        self.assertEqual(ur.classify_repo({"full_name": "virattt/ai-hedge-fund", "description": "any"}, self.cat_map), "LLM / AI Agents for Finance")
        self.assertEqual(ur.classify_repo({"full_name": "nkaz001/hftbacktest", "description": "any"}, self.cat_map), "Execution and HFT")
        self.assertEqual(ur.classify_repo({"full_name": "PyPortfolio/PyPortfolioOpt", "description": "any"}, self.cat_map), "Portfolio Optimization")

        # Unclassified quant repo routes to Candidates to Review
        unknown_quant = {
            "full_name": "research/novel-quant-method",
            "description": "A novel quantitative finance methodology for analyzing asset class behaviors.",
            "stars": 100,
        }
        self.assertTrue(ur.is_domain_relevant(unknown_quant, self.cat_map))
        self.assertEqual(ur.classify_repo(unknown_quant, self.cat_map), "Candidates to Review")

    def test_rl_vs_llm_agents(self):
        """Verify that reinforcement learning repos are not misclassified as LLM agents."""
        rl_repo = {
            "full_name": "tensortrade-org/tensortrade",
            "description": "An open source reinforcement learning framework for training, evaluating, and deploying robust trading agents.",
        }
        self.assertEqual(ur.classify_repo(rl_repo, self.cat_map), "Reinforcement Learning for Trading")

        llm_repo = {
            "full_name": "virattt/ai-hedge-fund",
            "description": "An AI Hedge Fund Team powered by LLM agents.",
        }
        self.assertEqual(ur.classify_repo(llm_repo, self.cat_map), "LLM / AI Agents for Finance")

    def test_timezone_naive_datetime(self):
        """Verify that timezone-naive datetimes parse cleanly and do not crash days_since()."""
        naive_str = "2026-04-07 12:27:59"
        parsed = ur.parse_date(naive_str)
        self.assertIsNotNone(parsed)
        self.assertIsNotNone(parsed.tzinfo)
        # Verify days_since does not throw TypeError: can't subtract offset-naive and offset-aware datetimes
        days = ur.days_since(naive_str)
        self.assertIsInstance(days, int)

    def test_candidates_not_truncated(self):
        """Candidates to Review isn't cut; research papers are cut to 50, Source Lists to 40 (#51), Market
        Microstructure to 3 more than CATEGORY_LIMIT and Academic Resources to 1 more (#15), and other sections to
        CATEGORY_LIMIT."""
        grouped = {
            "Candidates to Review": section((f"user/cand{i}", 100 + i) for i in range(35)),
            "Research Papers & Articles": section((f"user/paper{i}", 100 + i) for i in range(60)),
            "Source Lists": section((f"user/awesome-list{i}", 100 + i) for i in range(45)),
            "Backtesting": section((f"user/engine{i}", 100 + i) for i in range(35)),
            "Market Microstructure": section((f"user/order-book{i}", 100 + i) for i in range(35)),
            "Academic Resources": section((f"user/course{i}", 100 + i) for i in range(35)),
        }
        final = ur.finalize_categories(grouped, {})
        sizes = {category: len(repos) for category, repos in final.items()}
        expected = {"Candidates to Review": 35, "Research Papers & Articles": 50, "Source Lists": 40,
                    "Backtesting": ur.CATEGORY_LIMIT, "Market Microstructure": ur.CATEGORY_LIMIT + 3,
                    "Academic Resources": ur.CATEGORY_LIMIT + 1}
        self.assertEqual(sizes, expected)
        self.assertEqual([r["full_name"] for r in final["Backtesting"]],
                         [f"user/engine{i}" for i in range(34, 34 - ur.CATEGORY_LIMIT, -1)])
        self.assertEqual([r["full_name"] for r in final["Candidates to Review"]],
                         [f"user/cand{i}" for i in range(34, -1, -1)])

    def test_curated_repo_survives_a_full_section(self):
        """A low-scored curated repo keeps its place in a full section, and is listed by score (#30).

        Curated names are lower-case, and GitHub's aren't."""
        strong = [(f"big/engine{i}", 5000 + i) for i in range(ur.CATEGORY_LIMIT + 5)]
        grouped = {"Backtesting": section(strong + [("Small/Engine", 30)])}
        final = ur.finalize_categories(grouped, {"small/engine": "Backtesting"})
        best = [name for name, _ in sorted(strong, key=lambda pair: pair[1], reverse=True)][:ur.CATEGORY_LIMIT - 1]
        self.assertEqual([r["full_name"] for r in final["Backtesting"]], best + ["Small/Engine"])

    def test_a_curated_repo_is_pinned_in_its_entrys_section_by_its_id(self):
        """A curated repo listed under a name the run couldn't curate for it keeps its place in its entry's section by
        its id, in score order, and the weakest other repo gives way. In another section it isn't pinned (#44)."""
        strong = [(f"big/engine{i}", 5000 + i) for i in range(ur.CATEGORY_LIMIT)]
        best = [name for name, _ in sorted(strong, key=lambda pair: pair[1], reverse=True)]
        for section_name, kept in (("Backtesting", best[:-1] + ["A/New"]), ("Risk Modeling", best)):
            with self.subTest(curated_section=section_name):
                grouped = {"Backtesting": section(strong + [("A/New", 30)])}
                grouped["Backtesting"]["https://github.com/A/New"]["id"] = 1
                final = ur.finalize_categories(grouped, {}, curated_sections={1: section_name})
                self.assertEqual([r["full_name"] for r in final["Backtesting"]], kept)

    def test_curated_repos_are_never_cut(self):
        """With more curated repos than places, every curated repo stays and no other repo gets in (#30)."""
        lists = [f"seed/list{i}" for i in range(ur.LONGER_CATEGORIES["Source Lists"] + 2)]
        others = [(f"big/awesome-quant{i}", 9000 + i) for i in range(3)]
        grouped = {"Source Lists": section([(name, 40) for name in lists] + others)}
        final = ur.finalize_categories(grouped, {name: "Source Lists" for name in lists})
        self.assertEqual(sorted(r["full_name"] for r in final["Source Lists"]), sorted(lists))

    def test_a_stale_repo_gives_its_place_to_a_repo_that_isnt_stale(self):
        """A section's places go to repos that aren't stale first, each in score order, so a GitHub repo nobody has
        pushed to for STALE_AFTER_DAYS keeps its place only if no other repo is left to take it, and the best stale
        repos keep theirs. One that would have been listed but loses its place goes to Candidates to Review, after the
        candidates there, as a copy that names its section, and one that wouldn't have been is dropped. A repo
        STALE_SEED_LISTS seed lists link isn't stale, nor is a curated one, one pushed to STALE_AFTER_DAYS ago, one
        without a push date, an old paper or an old model. A curated repo takes only its own place, however high it
        ranks (#42)."""
        old, limit = pushed_days_ago(ur.STALE_AFTER_DAYS + 1), ur.CATEGORY_LIMIT

        def ranked_section(prefix, count, changes):
            # Stars 1,000 apart, so a date or a list, which add less, doesn't change the order.
            repos = section((f"dev/{prefix}{i}", 100_000 - 1000 * i) for i in range(count))
            for i, change in changes.items():
                repos[f"https://github.com/dev/{prefix}{i}"].update(change)
            return repos

        # Enough repos that aren't stale for every place.
        engines = ranked_section("engine", limit + 4, {
            0: {"pushed_at": old},  # the best repo: a candidate for review
            1: {"pushed_at": old, "seed_sources": [f"seed/list{n}" for n in range(ur.STALE_SEED_LISTS)]},
            2: {"pushed_at": old, "seed_sources": ["seed/list0"]},
            3: {"pushed_at": pushed_days_ago(ur.STALE_AFTER_DAYS)},
            4: {"pushed_at": None},
            5: {"pushed_at": old},  # curated
            limit - 1: {"pushed_at": old},  # in the last place it could have had: a candidate for review
            limit: {"pushed_at": old},  # the first repo below the cut, which is dropped
        })
        # Two places more than the repos that aren't stale: the two best stale repos, model0 and model10, keep theirs.
        # model1, the second best, is curated and isn't stale, and it takes only its own place.
        models = ranked_section("model", limit + 2, {i: {"pushed_at": old} for i in (0, 10, limit - 2, limit)})
        paper = {"type": "paper", "source": "arxiv", "full_name": "Paper", "html_url": ur.arxiv_url("1706.10059"),
                 "pushed_at": old}
        model = saved_hf_record("org/model", 10, 1000, pushed_at=old)
        unsorted = saved_record("dev/tool")
        final = ur.finalize_categories({
            "Backtesting": engines,
            "Risk Modeling": models,
            "Research Papers & Articles": {paper["html_url"]: paper},
            "AI Models & Datasets": {model["html_url"]: model},
            "Candidates to Review": {unsorted["html_url"]: unsorted},
        }, {"dev/engine5": "Backtesting", "dev/model1": "Risk Modeling"})
        self.assertEqual([r["full_name"] for r in final["Backtesting"]],
                         [f"dev/engine{i}" for i in range(limit + 4) if i not in (0, 2, limit - 1, limit)])
        self.assertEqual([r["full_name"] for r in final["Risk Modeling"]],
                         [f"dev/model{i}" for i in range(limit + 2) if i not in (limit - 2, limit)])
        self.assertEqual([(r["full_name"], r.get("stale_section")) for r in final["Candidates to Review"]],
                         [("dev/tool", None)] + [(f"dev/engine{i}", "Backtesting") for i in (0, 2, limit - 1)]
                         + [(f"dev/model{limit - 2}", "Risk Modeling")])
        self.assertNotIn("stale_section", engines["https://github.com/dev/engine0"])
        self.assertEqual((final["Research Papers & Articles"], final["AI Models & Datasets"]), ([paper], [model]))
        # Alone in their sections, they would keep their places if they were stale.
        self.assertEqual([ur.is_stale(record) for record in (paper, model)], [False, False])

    def test_candidates_purged_from_public_readme(self):
        """Verify Candidates to Review is absent from public README and preserved internally."""
        readme_text = ur.README_PATH.read_text(encoding="utf-8")
        self.assertNotIn("- [Candidates to Review]", readme_text)
        self.assertNotIn("## Candidates to Review", readme_text)

        data_json = json.loads(ur.DATA_PATH.read_text(encoding="utf-8"))
        self.assertNotIn("Candidates to Review", data_json)

        self.assertTrue(ur.CANDIDATES_JSON_PATH.exists())
        self.assertTrue(ur.CANDIDATES_MD_PATH.exists())

    def test_empty_sections_are_left_out_of_the_readme(self):
        """A section with no entries gets no heading and no link in the contents (#34)."""
        def repo(name):
            return {"full_name": f"dev/{name}", "html_url": f"https://github.com/dev/{name}", "description": name}

        readme = ur.generate_readme({
            "Backtesting": [repo("backtester")],
            "Risk Modeling": [],
            "Utilities": [repo("indicators")],
            "Candidates to Review": [repo("unsorted")],
        })
        self.assertIn("- [Backtesting](#backtesting)", readme)
        self.assertIn("- [Utilities](#utilities)", readme)
        self.assertLess(readme.index("### Backtesting"), readme.index("### Utilities"))
        self.assertNotIn("Risk Modeling", readme)
        self.assertNotIn("No repositories found", readme)
        self.assertNotIn("Candidates to Review", readme)

    def test_every_public_section_is_in_one_pillar(self):
        """The README's seven pillars list every public section once, and nothing else: a section that no pillar
        lists would stop the run, one listed twice would be listed twice, and a misspelt one never would be (#15)."""
        listed = [section for sections in ur.PILLARS.values() for section in sections]
        self.assertEqual(len(ur.PILLARS), 7)
        self.assertEqual(sorted({section for section in listed if listed.count(section) > 1}), [])
        self.assertEqual(sorted(listed), sorted(set(ur.CATEGORIES) - ur.INTERNAL_CATEGORIES))

    def test_the_readme_groups_its_sections_under_their_pillars(self):
        """Each pillar gets a heading, in PILLARS's order, and its sections get headings a level below, in the
        pillar's order, whatever order the run gives them in. The contents list nests each section under its pillar,
        and a pillar whose sections are all empty is left out, as an empty section is (#34). Each heading keeps its
        text, so a section keeps its link (#15)."""
        def repo(name):
            return {"full_name": f"dev/{name}", "html_url": f"https://github.com/dev/{name}", "description": name}

        readme = ur.generate_readme({
            "Source Lists": [repo("lists")],
            "Utilities": [repo("indicators")],
            "Risk Modeling": [],
            "Backtesting": [repo("backtester")],
            "Candidates to Review": [repo("unsorted")],
        })
        self.assertEqual([line for line in readme.splitlines() if line.startswith("#")], [
            "# Awesome Quant", "## Contents",
            "## Core Engines & Platforms", "### Backtesting", "### Utilities",
            "## Research, Papers & Career", "### Source Lists",
            "## Contribution Guidelines", "## Disclaimer", "## License",
        ])
        self.assertEqual(readme.split("## Contents\n\n")[1].split("\n\n")[0].splitlines(), [
            "- [Core Engines & Platforms](#core-engines--platforms)",
            "  - [Backtesting](#backtesting)",
            "  - [Utilities](#utilities)",
            "- [Research, Papers & Career](#research-papers--career)",
            "  - [Source Lists](#source-lists)",
        ])
        self.assertIn("### Backtesting\n\n- [dev/backtester](https://github.com/dev/backtester)", readme)

    def test_every_heading_in_the_readme_has_its_own_anchor(self):
        """No two of the headings the README can have share an anchor, so each link in the contents leads to its own
        heading. A section's anchor is made as it was before the pillars, so a link to a section still works. The
        anchors pinned here drop what GitHub drops, such as "&", "(" and "/", and keep what it keeps, such as the
        hyphens of Event-Driven Trading and Time-Series Databases & Data Infrastructure (#15)."""
        headings = ["Awesome Quant", "Contents", *ur.PILLARS,
                    *[section for section in ur.CATEGORIES if section not in ur.INTERNAL_CATEGORIES],
                    "Contribution Guidelines", "Disclaimer", "License"]
        anchors = [ur.heading_anchor(heading) for heading in headings]
        self.assertEqual(sorted({anchor for anchor in anchors if anchors.count(anchor) > 1}), [])
        pinned = {
            "Brokerage & Exchange APIs (Execution Frameworks)": "brokerage--exchange-apis-execution-frameworks",
            "LLM / AI Agents for Finance": "llm--ai-agents-for-finance",
            "Event-Driven Trading": "event-driven-trading",
            "Time-Series Databases & Data Infrastructure": "time-series-databases--data-infrastructure",
        }
        self.assertEqual({section: ur.heading_anchor(section) for section in pinned}, pinned)

    def test_a_section_that_no_pillar_lists_stops_the_readme(self):
        """A section with entries that no pillar lists is an error that names it, so it can't drop out of the README
        with its entries. An empty one is left out, like any empty section (#15)."""
        entry = {"full_name": "dev/engine", "html_url": "https://github.com/dev/engine"}
        with self.assertRaisesRegex(ValueError, "Unsorted Section"):
            ur.generate_readme({"Backtesting": [entry], "Unsorted Section": [entry]})
        self.assertNotIn("Unsorted Section", ur.generate_readme({"Backtesting": [entry], "Unsorted Section": []}))

    def assert_license_section(self, text):
        """`text`, a License section, dedicates the list to the public domain under CC0-1.0 and puts the code in
        scripts/ under the MIT License, linking each license's file. It says that the quoted descriptions belong to
        their authors, and each license file holds the license its link names (#40)."""
        text = " ".join(text.split())  # Markdown can wrap a sentence, or a link's text, across lines.
        self.assertIn("dedicated to the public domain under [CC0-1.0](LICENSE)", text)
        self.assertIn("`scripts/` is under the [MIT License](scripts/LICENSE)", text)
        self.assertIn("belong to their authors", text)
        for target, first_line in (("LICENSE", "Creative Commons Legal Code"), ("scripts/LICENSE", "MIT License")):
            self.assertEqual((ur.REPO_ROOT / target).read_text(encoding="utf-8").splitlines()[0], first_line)

    def test_readme_says_its_generated_and_links_the_guide_and_the_licenses(self):
        """The README says it's generated, in a comment above the title that anyone editing the file sees first, and
        in its Contribution Guidelines, which link the curated mappings and CONTRIBUTING.md. Each file it links exists,
        and its License section passes assert_license_section (#40)."""
        readme = ur.generate_readme({
            "Backtesting": [{"full_name": "dev/engine", "html_url": "https://github.com/dev/engine"}],
        })
        self.assertRegex(readme.splitlines()[0], r"^<!-- Generated .*CONTRIBUTING\.md.* -->$")
        guidelines = readme.split("## Contribution Guidelines\n")[1].split("\n## ")[0]
        self.assertIn("This README is generated", guidelines)
        links = local_links(readme)
        self.assertEqual(sorted(links), ["CONTRIBUTING.md", "LICENSE", "data/curated_mappings.json", "scripts/LICENSE"])
        self.assertEqual([link for link in links if not (ur.REPO_ROOT / link).is_file()], [])
        self.assertIn("\n## License\n", readme)
        self.assert_license_section(readme.split("\n## License\n")[1])

    def test_the_contribution_guide_shows_an_entry_the_curated_checks_accept(self):
        """CONTRIBUTING.md's example entry passes the checks the curated file's entries pass: its id loads and it
        names a section, with no keys but category, id and notes. No curated entry has the example's id, so an entry
        copied from the example that kept it fails here, not in the daily run. Each file the guide links exists, and
        its License section passes assert_license_section (#40)."""
        guide = (ur.REPO_ROOT / "CONTRIBUTING.md").read_text(encoding="utf-8")
        example = json.loads("{" + re.search(r"```json\n(.*?)```", guide, re.S).group(1) + "}")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "curated_mappings.json"
            path.write_text(json.dumps(example), encoding="utf-8")
            with mock.patch.object(ur, "CURATED_MAPPINGS_PATH", path), contextlib.redirect_stderr(io.StringIO()) as log:
                categories, _, ids = ur.load_curated_mappings()
        self.assertEqual(log.getvalue(), "")
        self.assertEqual(sorted(ids), sorted(name.lower() for name in example))
        for name, entry in example.items():
            self.assertLessEqual(set(entry), {"category", "id", "notes"})
            self.assertIn(categories[name.lower()], set(ur.CATEGORIES) - ur.INTERNAL_CATEGORIES)
        self.assertEqual([name for name, repo_id in self.curated_ids.items() if repo_id in ids.values()], [])
        self.assertEqual([link for link in local_links(guide) if not (ur.REPO_ROOT / link).is_file()], [])
        self.assertIn("\n## License\n", guide)
        self.assert_license_section(guide.split("\n## License\n")[1])

    def test_every_test_module_runs_in_both_workflows_and_the_guide(self):
        """The tests workflow, the daily job and CONTRIBUTING.md's command each run every test module in scripts/. A
        module left out of a workflow would never run there, as test_language_page.py, new in #15, could have been."""
        modules = sorted(f"scripts.{path.stem}" for path in (ur.REPO_ROOT / "scripts").glob("test_*.py"))
        self.assertIn("scripts.test_language_page", modules)
        for name in (".github/workflows/tests.yml", ".github/workflows/update-readme.yml", "CONTRIBUTING.md"):
            with self.subTest(file=name):
                text = (ur.REPO_ROOT / name).read_text(encoding="utf-8")
                self.assertEqual(sorted(set(re.findall(r"scripts\.test_\w+", text))), modules)

    def test_saved_data_files_load(self):
        """The saved data files have the shape the next run needs, so a broken hand edit fails here first (#47)."""
        for path in (ur.DATA_PATH, ur.CANDIDATES_JSON_PATH):
            ur.load_saved_records(path)

    def test_cornerstone_presence_in_readme(self):
        """Verify cornerstone repos are present in public README."""
        # The daily job runs this before committing, so each is found by its curated id, as the run finds it: a rename
        # upstream, or one that only changes case, mustn't stop the update (#96).
        cornerstones = [
            "QuantConnect/Lean",
            "vnpy/vnpy",
            "nautechsystems/nautilus_trader",
            "virattt/ai-hedge-fund",
            "TauricResearch/TradingAgents",
            "akfamily/akshare",
            "waditu/tushare",
            "quantopian/zipline",
            "shiyu-coder/Kronos",
            "google-research/timesfm",
            "bbfamily/abu",
            "UFund-Me/Qbot",
            "nkaz001/hftbacktest",
            "PyPortfolio/PyPortfolioOpt",
        ]
        missing = missing_cornerstones(cornerstones, ur.README_PATH.read_text(encoding="utf-8"), self.curated_ids,
                                       ur.load_saved_records(ur.DATA_PATH))
        self.assertEqual(missing, [], "cornerstone repos missing from README.md")

    def test_a_cornerstone_is_found_by_the_id_of_its_curated_entry(self):
        """GitHub renamed the cornerstone dev/engine, keeping its id, and the run saved and listed it under the new
        name (#44): it isn't missing, whether the new name is another owner's or only changes case (#96). It's missing
        when the README doesn't list it, and when no saved repo has its id, even with another repo listed under its
        old name. It's missing when it isn't curated with an id, even listed under its curated name. A paper among the
        records has no id, and doesn't count."""
        paper = {"type": "paper", "source": "arxiv", "full_name": "Paper 2601.00001",
                 "html_url": "https://arxiv.org/abs/2601.00001"}
        cases = [
            ("moved to another owner", {"dev/engine": 7}, saved_record("new-owner/engine", id=7), "new-owner/engine",
             []),
            ("renamed in case only", {"dev/engine": 7}, saved_record("Dev/ENGINE", id=7), "Dev/ENGINE", []),
            ("not in the README", {"dev/engine": 7}, saved_record("new-owner/engine", id=7), "other/repo",
             ["Dev/Engine"]),
            ("gone, another repo has its name", {"dev/engine": 7}, saved_record("dev/engine", id=8), "dev/engine",
             ["Dev/Engine"]),
            ("not curated with an id", {}, saved_record("dev/engine", id=7), "dev/engine", ["Dev/Engine"]),
        ]
        for case, curated_ids, record, listed, missing in cases:
            readme = f"- [{listed}](https://github.com/{listed}) `Python`\n"
            with self.subTest(case=case):
                self.assertEqual(missing_cornerstones(["Dev/Engine"], readme, curated_ids, [paper, record]), missing)

    def test_candidates_license_parity(self):
        """Verify that Candidates to Review preserves license information for metadata parity."""
        import tempfile
        original_json_path = ur.CANDIDATES_JSON_PATH
        original_md_path = ur.CANDIDATES_MD_PATH
        original_data_path = ur.DATA_PATH
        try:
            with tempfile.TemporaryDirectory() as tmpdir:
                tmp_path = Path(tmpdir)
                ur.CANDIDATES_JSON_PATH = tmp_path / "candidates.json"
                ur.CANDIDATES_MD_PATH = tmp_path / "candidates.md"
                ur.DATA_PATH = tmp_path / "github_repos.json"

                mock_grouped = {
                    "Backtesting": [],
                    "Candidates to Review": [
                        {
                            "full_name": "candidate/licensed-repo",
                            "html_url": "https://github.com/candidate/licensed-repo",
                            "description": "A candidate repo with MIT license",
                            "language": "Python",
                            "stars": 50,
                            "license": {"spdx_id": "MIT"},
                        },
                        {
                            "full_name": "candidate/string-licensed-repo",
                            "html_url": "https://github.com/candidate/string-licensed-repo",
                            "description": "A candidate repo with string license",
                            "language": "Python",
                            "stars": 60,
                            "license": "Apache-2.0",
                        },
                    ],
                }
                ur.save_data(mock_grouped)
                saved_candidates = json.loads(ur.CANDIDATES_JSON_PATH.read_text(encoding="utf-8"))
                self.assertEqual(len(saved_candidates), 2)
                self.assertEqual(saved_candidates[0]["license"], "MIT")
                self.assertEqual(saved_candidates[1]["license"], "Apache-2.0")
                # Candidates saved without a type are GitHub repos; the saved type lets the next run treat them so.
                self.assertEqual([c["type"] for c in saved_candidates], ["github", "github"])
        finally:
            ur.CANDIDATES_JSON_PATH = original_json_path
            ur.CANDIDATES_MD_PATH = original_md_path
            ur.DATA_PATH = original_data_path

    def test_an_entry_names_its_license(self):
        """An entry names its repo's license, as saved or as GitHub's search gives it. One without a license says
        "no license", and one whose license GitHub couldn't match to a standard license, NOASSERTION, says "custom
        license". The README says what the two mean (#42)."""
        def label(license_info):
            return ur.repo_to_markdown(saved_record("dev/engine", license=license_info)).rsplit(" · ", 1)[1]

        cases = [
            ("MIT", "license MIT"),
            ({"key": "apache-2.0", "name": "Apache License 2.0", "spdx_id": "Apache-2.0"}, "license Apache-2.0"),
            ({"spdx_id": None, "name": "A License"}, "license A License"),
            (None, "no license"),
            ("", "no license"),
            ({}, "no license"),
            ("NOASSERTION", "custom license"),
            ({"key": "other", "name": "Other", "spdx_id": "NOASSERTION"}, "custom license"),
        ]
        self.assertEqual([label(value) for value, _ in cases], [expected for _, expected in cases])
        readme = " ".join(ur.generate_readme({"Backtesting": [saved_record("dev/engine")]}).split())
        self.assertIn("*no license* means the repo has no license file, which [generally means]"
                      "(https://choosealicense.com/no-permission/) no permission", readme)
        self.assertIn("*custom license* means GitHub couldn't match its license to a standard one", readme)

    def test_an_entry_quotes_its_description_without_emoji_and_shortened(self):
        """An entry quotes its repo's description, or its model's, without emoji or GitHub's emoji shortcodes, such
        as ":fire:", and says "No description provided." for a description of only emoji. Other symbols stay, and so
        do a zero-width joiner that isn't before an emoji and colons that aren't a shortcode's. A description longer
        than DESCRIPTION_LIMIT characters without its emoji gives its whole sentences that fit, or if its first
        sentence is longer, that sentence cut at a word and ended with "…". "e.g." and an initial don't end a
        sentence. The saved data keeps the whole description (#42)."""
        limit = tu.DESCRIPTION_LIMIT
        first, second = "A" * 99 + ".", "B" * (limit - 102) + "."
        both = f"{first} {second}"  # DESCRIPTION_LIMIT characters, in two sentences
        long_sentence = "Factor models, e.g. Fama-French, from J. Smith's notes " + "with more words " * (limit // 16)
        colons = "At 09:30:00 a:b:c, :30: and :TODO: or :camelCase: tags, :py:func:x and std::map: stay."
        english = f"{'A' * (limit - 30)} rules."  # then a sentence in Chinese, Japanese or Korean
        cases = [
            ("\U0001F50E \U0001F4C8 \U0001F40D \U0001F4B0  Backtest trading strategies in Python.",
             "Backtest trading strategies in Python."),
            ("Lightning \u26A1\uFE0F fast forecasting. \U0001F916", "Lightning fast forecasting."),
            ("\u2600\uFE0E Sunny days", "Sunny days"),  # a text presentation selector
            ("\U0001F469\u200D\U0001F4BB Tools for quants \u2B50", "Tools for quants"),  # joined emoji
            ("\U0001F3F4\U000E0067\U000E0062\U000E0073\U000E0063\U000E0074\U000E007F Data", "Data"),  # a flag
            ("1\uFE0F\u20E3 Install", "1 Install"),  # a keycap
            ("\U0001F1E8\U0001F1F3 A-share data", "A-share data"),  # a country's flag
            ("FinRL®: 金融强化学习 on 2×2 grids", "FinRL®: 金融强化学习 on 2×2 grids"),
            ("\u0915\u094D\u200D\u0937", "\u0915\u094D\u200D\u0937"),  # a joiner in Devanagari
            (":boar: :bear: Deep learning for stocks :fire::zap:", "Deep learning for stocks"),  # shortcodes
            (colons, colons),  # colons that aren't a shortcode's
            # Chinese, Japanese and Korean have no capitals, so a sentence can start with any of their characters.
            *[(f"{english} {word * 12}", english) for word in ("金融", "かな", "한국")],
            (both, both),
            ("\U0001F680 " * 5 + both, both),  # the length is counted without the emoji
            (f"{both} Cc.", both),
            (f"{first} {'B' * limit}.", first),
            ("x" * (limit + 5), "x" * (limit - 1) + "…"),
        ]
        self.assertEqual([tu.entry_description(text) for text, _ in cases], [expected for _, expected in cases])
        cut = tu.entry_description(long_sentence)
        self.assertEqual((cut[-1], len(cut) <= limit, long_sentence.startswith(cut[:-1] + " ")), ("…", True, True))
        self.assertIn("e.g. Fama-French, from J. Smith's notes with more words", cut)

        engine_description, model_description = f"\U0001F680 {first} {'B' * limit}.", f"{first} {'B' * limit}."
        record = saved_record("dev/engine", description=engine_description)
        model = saved_hf_record("org/model", 10, 1000, description=model_description)
        self.assertIn(f"(https://github.com/dev/engine) — {first} `", ur.repo_to_markdown(record))
        emoji_only = saved_record("dev/emoji", description="\U0001F680 \U0001F4C8")
        self.assertIn("(https://github.com/dev/emoji) — No description provided. `", ur.repo_to_markdown(emoji_only))
        self.assertIn(f"(https://huggingface.co/org/model) — {first} \U0001F917", ur.repo_to_markdown(model))
        tmp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(tmp_dir.cleanup)
        tmp = Path(tmp_dir.name)
        with mock.patch.multiple(ur, DATA_DIR=tmp, DATA_PATH=tmp / "github_repos.json",
                                 CANDIDATES_JSON_PATH=tmp / "candidates.json",
                                 CANDIDATES_MD_PATH=tmp / "candidates.md"):
            ur.save_data({"Backtesting": [record], "AI Models & Datasets": [model], "Candidates to Review": []})
        saved = json.loads((tmp / "github_repos.json").read_text(encoding="utf-8"))
        self.assertEqual([saved["Backtesting"][0]["description"], saved["AI Models & Datasets"][0]["description"]],
                         [engine_description, model_description])

    def test_topics_are_saved(self):
        """GitHub repos and candidates are saved with their topics, so a run that can't look them up still
        classifies on them (#51)."""
        repo = {"full_name": "dev/engine", "type": "github", "html_url": "https://github.com/dev/engine",
                "description": "Backtesting engine", "topics": ["backtesting", "python"]}
        paper = {"full_name": "A paper", "type": "paper", "html_url": "https://arxiv.org/abs/2401.00001"}
        candidate = {"full_name": "dev/tool", "html_url": "https://github.com/dev/tool", "description": "Tools",
                     "topics": ["trading"]}
        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp = Path(tmp_dir)
            with mock.patch.object(ur, "DATA_PATH", tmp / "github_repos.json"), \
                    mock.patch.object(ur, "CANDIDATES_JSON_PATH", tmp / "candidates.json"), \
                    mock.patch.object(ur, "CANDIDATES_MD_PATH", tmp / "candidates.md"):
                ur.save_data({"Backtesting": [repo], "Research Papers & Articles": [paper],
                              "Candidates to Review": [candidate]})
                saved = json.loads((tmp / "github_repos.json").read_text(encoding="utf-8"))
                candidates = json.loads((tmp / "candidates.json").read_text(encoding="utf-8"))
        self.assertEqual(saved["Backtesting"][0]["topics"], ["backtesting", "python"])
        self.assertNotIn("topics", saved["Research Papers & Articles"][0])  # only GitHub repos have topics
        self.assertEqual(candidates[0]["topics"], ["trading"])


class TestRulesWithCuratedMappingsAndSearches(unittest.TestCase):
    """The section rules with the run's data: the curated mappings settle what the rules can't, and the rules file what
    the searches find (#51, #67, #69)."""

    def test_repos_no_section_scores_for_are_curated(self):
        curated, _, _ = ur.load_curated_mappings()
        self.assertEqual(curated.get("nofxaios/nofx"), "LLM / AI Agents for Finance")
        self.assertEqual(curated.get("stocksharp/stocksharp"), "Research Frameworks")  # a trading platform, like vnpy
        self.assertEqual(curated.get("jerbouma/financedatabase"), "Data and Feeds")

    def test_candidates_judged_and_accepted_are_curated(self):
        """No section rule files these four either, so only their curated entries list them (#15)."""
        curated, _, _ = ur.load_curated_mappings()
        for name, section in (("rsheftel/pandas_market_calendars", "Time-Series Databases & Data Infrastructure"),
                              ("finhackcn/finhack", "Research Frameworks"),
                              ("hosseinmoein/dataframe", "Time-Series Databases & Data Infrastructure"),
                              ("gloom-sh/gloomberb", "Financial Visualization & Dashboards")):
            with self.subTest(name=name):
                self.assertEqual(curated.get(name), section)

    def test_lists_that_move_to_source_lists_are_curated(self):
        """The six lists the scores move to Source Lists are curated, so its limit never cuts them (#51)."""
        curated, _, _ = ur.load_curated_mappings()
        for name in ("firmai/financial-machine-learning", "botcrypto-io/awesome-crypto-trading-bots",
                     "offciercia/ultimate-defi-research-base", "cbailes/awesome-deep-trading", "akfamily/akhub",
                     "labinatorsolutions/awesome-institutional-trading"):
            with self.subTest(name=name):
                self.assertEqual(curated.get(name), "Source Lists")

    def test_references_the_rule_on_stale_repos_would_drop_are_curated(self):
        """Four references nobody has pushed to in five years, which fewer than two seed lists link, are curated in
        the sections they're listed in, so the rule on stale repos keeps them (#42)."""
        curated, _, _ = ur.load_curated_mappings()
        for name, section in (("mfrdixon/ml_finance_codes", "Machine Learning for Trading"),
                              ("yli188/worldquant_alpha101_code", "Alpha Research"),
                              ("yhilpisch/dawp", "Academic Resources"),
                              ("marcoscarreira/dermanpapers", "Academic Resources")):
            with self.subTest(name=name):
                self.assertEqual(curated.get(name), section)

    def test_repos_whose_topics_tip_a_tie_to_the_wrong_section_are_curated(self):
        """Their text ties the right section with others, and their topics add a point to another of those (#51)."""
        curated, _, _ = ur.load_curated_mappings()
        for name, section in (("husainm97/quant-lab-alpha", "Factor Investing & Smart Beta"),
                              ("mirror29/inalpha", "Research Frameworks"),
                              ("je-suis-tm/web-scraping", "Alternative Data & Web Scraping")):
            with self.subTest(name=name):
                self.assertEqual(curated.get(name), section)

    def test_the_tca_library_and_arcticdb_are_curated(self):
        """tcapy is curated so the README keeps it whatever the TCA searches return, under Market Microstructure,
        which took in TCA's section (#15). ArcticDB is curated because no section rule files it, so it would go to
        Candidates to Review. Before #70, the domain check dropped it too, since its description names no finance
        term (#67). With the description and topics of its saved record, the test checks that it now passes the
        domain check and that no rule files it. If either changes, its curated note needs a second look (#70)."""
        curated, _, _ = ur.load_curated_mappings()
        for name, section in (("cuemacro/tcapy", "Market Microstructure"),
                              ("man-group/arcticdb", "Time-Series Databases & Data Infrastructure")):
            with self.subTest(name=name):
                self.assertEqual(curated.get(name), section)

        arcticdb = {
            "full_name": "man-group/ArcticDB",
            "description": "ArcticDB is a high performance, serverless DataFrame database built for the Python "
                           "Data Science ecosystem.",
            "topics": ["big-data", "data", "data-analysis", "data-science", "database", "dataframe", "pandas",
                       "quantitative-analysis", "quantitative-finance", "quantitative-trading"],
        }
        self.assertTrue(ur.is_domain_relevant(arcticdb))
        self.assertEqual(ur.classify_repo(arcticdb, {}), "Candidates to Review")

    def test_tca_is_merged_into_market_microstructure(self):
        """Transaction Cost Analysis (TCA) & Market Impact isn't a section any more, nor a rule: Market Microstructure
        runs its two searches, as they were, and test_classify.py checks that its rule files what they find (#15)."""
        merged = "Transaction Cost Analysis (TCA) & Market Impact"
        self.assertNotIn(merged, ur.CATEGORIES)
        self.assertNotIn(merged, {rule.section for rule in cl.SECTION_RULES})
        for query in ('"transaction cost analysis" stars:>10 fork:false archived:false',
                      '"market impact" stars:>10 fork:false archived:false'):
            with self.subTest(query=query):
                self.assertIn(query, ur.CATEGORIES["Market Microstructure"])

    def test_interview_learning_is_merged_into_academic_resources(self):
        """Interview / Learning isn't a section any more, nor a rule: Academic Resources' rule has its keywords, as
        test_classify.py checks, and its one entry, LLMQuant/quant-wiki, is curated there (#15)."""
        merged = "Interview / Learning"
        self.assertNotIn(merged, ur.CATEGORIES)
        self.assertNotIn(merged, {rule.section for rule in cl.SECTION_RULES})
        curated, _, _ = ur.load_curated_mappings()
        self.assertEqual(curated.get("llmquant/quant-wiki"), "Academic Resources")

    def test_sections_with_searches_have_rules(self):
        """The rules file what the searches find, so a section with searches but no rule gets none of it. A rule
        for a section missing from CATEGORIES would add a section of its own (#67)."""
        ruled = {rule.section for rule in cl.SECTION_RULES}
        searched = {section for section, queries in ur.CATEGORIES.items() if queries}
        self.assertEqual(sorted(searched - ruled), [])
        self.assertEqual(sorted(ruled - set(ur.CATEGORIES)), [])

    def test_repos_the_replacement_searches_find_are_filed_there(self):
        """Each query that replaced one finding nothing or one repo found the repo beside it on 2026-12-08. The
        repo's real name, description and topics pass the domain check and file it under the query's section. Each
        query keeps its star threshold, which can leave a query finding nothing as surely as its words can (#69)."""
        found = [
            # Sections with five or fewer entries
            ('"fx trading" stars:>20', "raidastauras/Trading-Bot", "Code for automated FX trading",
             ["forex-bot", "forex-trading", "oanda-api", "price-forecast", "time-series-forecast", "trading",
              "trading-bot"]),
            ('"commodity futures" stars:>20', "LowinLi/fushare",
             "A utility for fundamentals data of China commodity futures", ["fundamental", "future", "quant"]),
            ('"alternative data" stars:>20', "guanquann/Stocksera",
             "Finance application that provides more than 60 different alternative data to retail investors",
             ["cryptocurrency", "daytrading", "due-diligence", "finance", "financial-data", "ibkr", "investing",
              "market-data", "options-trading", "reddit", "stock", "stock-market", "stocks", "trading",
              "yahoo-finance"]),
            ('"quantum finance" stars:>10', "siyuan-bruce/Quantum-Finance",
             "This repository is a collection of papers on quantum finance.", []),
            ('"smart beta" stars:>20', "sanjeevai/smart-beta-portfolio-optimization",
             "Built a smart beta portfolio and compared it to a benchmark index by calculating the tracking error. "
             "Built a portfolio using quadratic programming to optimize the weights..",
             ["benchmark", "beta", "etf", "funds", "portfolio-management", "portfolio-optimization",
              "smart-beta-portfolios", "stock"]),
            ('"factor investing" stars:>20', "prmkowalski/filib", "Factor Investing Library", []),
            ("risk model portfolio stars:>20", "datudar/equity-risk-model",
             ":chart: A fundamental equity risk model that decomposes the risk of a portfolio by factors and "
             "individual securities", ["equities", "risk-analysis", "risk-management", "risk-modelling"]),
            ('"value at risk" portfolio stars:>20', "alaameloh/Stock-Risk-Analysis",
             "Financial risk analysis on a stocks portfolio through the VaR (Value at Risk), using Monte Carlo "
             "Simulation and Multiple Linear Regression.", []),
            ('"risk management" finance stars:>50', "fortitudo-tech/pcrm-book",
             "Portfolio Construction and Risk Management book's Python code.",
             ["asset-allocation", "asset-management", "conditional-value-at-risk", "cvar", "cvar-optimization",
              "efficient-frontier", "entropy-pooling", "finance", "investment", "investment-analysis", "investments",
              "portfolio-construction", "portfolio-optimization", "quant", "quantamental", "quantitative-finance",
              "risk", "risk-adjusted-return", "risk-management", "simulation"]),
            ('"financial sentiment" stars:>20', "ProsusAI/finBERT", "Financial Sentiment Analysis with BERT", []),
            ('"yield curve" stars:>20', "ahgperrin/PyCurve",
             "PyCurve : Python Yield Curve is a package created in order to interpolate yield curve, create "
             "parameterized curve and create stochastic simulation.",
             ["curve", "finance", "hull-white", "stochastic-processes", "vasicek", "yield"]),
            ('"credit risk" model stars:>20', "ing-bank/skorecard",
             "scikit-learn compatible tools for building credit risk acceptance models",
             ["credit-risk", "creditrisk", "logistic-regression", "machine-learning", "scikit-learn", "scorecard",
              "scorecard-model", "scorecards"]),
            ('"impermanent loss" stars:>20', "makemake-kbo/sdhasidhas",
             "v4 hook to automatically hedge impermanent loss with options", []),
            # The other sections below the 20-entry limit
            ('earnings "trading bot" stars:>20', "Ben-Sherman/quarterly-earnings-machine-learning-algo",
             "A Commission-Free Algo Trading Bot By Machine Learning Company SEC Filing Language", []),
            ('"performance attribution" stars:>10', "yl2/pa", "Performance Attribution for Equity Portfolios", []),
            ('"avellaneda stoikov" stars:>150', "fedecaccia/avellaneda-stoikov",
             "Avellaneda-Stoikov HFT market making algorithm implementation", []),
            ('"formulaic alpha" stars:>200', "yli188/WorldQuant_alpha101_code",
             "Code implementation of the Quantigic 101 Formulaic Alphas", []),
            ('"implied volatility" stars:>100', "boyac/pyOptionPricing",
             "Option pricing based on Black-Scholes processes, Monte-Carlo simulations with Geometric Brownian "
             "Motion, historical volatility, implied volatility, Greeks hedging",
             ["blackscholes", "derivatives", "investment-banking", "option-pricing", "volatility"]),
            ('"high frequency trading" framework stars:>50', "bradleyboyuyang/ML-HFT",
             " High frequency trading (HFT) framework built for futures using machine learning and deep learning "
             "techniques",
             ["deep-learning", "futures", "high-frequency-trading", "machine-learning", "orderbook-imbalance",
              "orderbook-tick-data"]),
            ('"optimal execution" stars:>20', "joshuapjacob/almgren-chriss-optimal-execution",
             "An optimal trading trajectory solver.", ["finance", "numerical-analysis", "trading"]),
            # Sections at the 20-entry limit
            ('"crypto quant" stars:>20', "51bitquant/howtrader",
             "Howtrader: A crypto quant framework for developing, backtesting, and executing your own trading "
             "strategies. Seamlessly integrates with TradingView and other third-party signals. Simply send a post "
             "request to automate trading and order placement. Supports Binance and Okex exchanges.",
             ["51bitquant", "algo", "binance", "binance-api", "binance-bot", "binance-trader", "bitcoin",
              "cryptocurrency", "eth", "okx-exchange", "okx-v5", "python", "quant", "quantitative", "trader", "trading",
              "tradingview", "tradingview-alert", "tradingview-webhooks", "vnpy"]),
            ("defi backtest stars:>20", "Logarithm-Labs/fractal-defi",
             "Open-source Python research library for DeFi strategies.    Compose protocol-agnostic entities "
             "(lending, perps, DEX and LP) into typed strategies - backtest, simulate, track experiments. ",
             ["aave", "backtesting", "defi", "ethereum", "financial-engineering", "hyperliquid", "python", "uniswap"]),
            ('"quantitative finance" framework stars:>100', "LLMQuant/quant-mind",
             "QuantMind is an open source agent-native knowledge extraction and retrieval framework for quantitative "
             "finance.",
             ["agent", "context-engineering", "data", "harness-engineering", "knowledge", "llm", "pipeline",
              "quantitative-finance", "quantitative-research", "workflow"]),
            ('"quantitative trading framework" stars:>50', "paulran/aioquant",
             "Asynchronous event I/O driven quantitative trading framework.", []),
            ('"quantitative finance" book stars:>50', "souzatharsis/open-quant-live-book",
             "An open source, hands-on and fully reproducible book in quantitative finance, data science and "
             "econophysics. Join us and help Make Wall Street Great Again!",
             ["algo-trading", "altdata", "data-science", "econophysics", "financial-analysis", "financial-markets",
              "machine-learning", "open-source", "quantitative-finance"]),
            ('"deep learning" trading stars:>100', "Rachnog/Deep-Trading",
             "Algorithmic trading with deep learning experiments", []),
        ]
        sections = {query.split(" fork:")[0]: section
                    for section, queries in ur.CATEGORIES.items() for query in queries}
        for query, full_name, description, topics in found:
            repo = {"full_name": full_name, "description": description, "topics": topics}
            with self.subTest(query=query, repo=full_name):
                self.assertIn(query, sections)
                self.assertTrue(ur.is_domain_relevant(repo))
                self.assertEqual(ur.classify_repo(repo, {}), sections[query])

    def test_the_defi_toolkit_the_impermanent_loss_search_finds_is_curated(self):
        """gauss314/defi names DeFi outside a list and impermanent loss only inside one, so the rules file it under
        Crypto Quant, where the limit cuts it (#69)."""
        curated, _, _ = ur.load_curated_mappings()
        self.assertEqual(curated.get("gauss314/defi"), "DeFi & MEV")


def section(names_and_stars):
    """A category as collect_repositories() groups it, {html_url: record}, from (name, stars) pairs."""
    records = (saved_record(name, stars=stars, stargazers_count=stars) for name, stars in names_and_stars)
    return {record["html_url"]: record for record in records}


def pushed_days_ago(days):
    """A push date `days` days before now, as GitHub gives it."""
    return (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%SZ")


def scholar_result(name):
    """A Google Scholar result as SerpApi returns it, with its link at https://scholar.example/<name>."""
    return {"title": f"Paper {name}", "link": f"https://scholar.example/{name}", "snippet": "An abstract.",
            "publication_info": {"summary": "A Author - Journal, 2024 - example.org"}}


def saved_scholar_result(name, days_ago):
    """A Google Scholar result as saved `days_ago` days after it was found, or before found_at was saved, if None."""
    record = {"type": "paper", "source": "scholar", "search_keyword": "saved keyword", "full_name": f"Paper {name}",
              "html_url": f"https://scholar.example/{name}", "description": "An abstract.", "pushed_at": None}
    if days_ago is not None:
        found = dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=days_ago)
        record["found_at"] = found.strftime("%Y-%m-%dT%H:%M:%SZ")
    return record


def hf_item(hf_id, likes, downloads, pushed_at=RECENT_PUSH, task=None):
    """A model or dataset as Hugging Face's API describes it, with each field a record is made from."""
    item = {"id": hf_id, "likes": likes, "downloads": downloads, "lastModified": pushed_at}
    if task:
        item["pipeline_tag"] = task
    return item


def saved_hf_record(hf_id, likes, downloads, is_dataset=False, **extra):
    """A Hugging Face model (or dataset) as stored in data/github_repos.json."""
    record = {"type": "huggingface_dataset" if is_dataset else "huggingface", "source": "huggingface",
              "full_name": hf_id, "html_url": ur.huggingface_url(hf_id, is_dataset), "description": "",
              "stars": likes, "stargazers_count": likes,  # save_data() writes both
              "downloads": downloads, "pushed_at": RECENT_PUSH}
    record.update(extra)
    return record


class FakeHuggingFace:
    """Stands in for requests.get against Hugging Face's API and its cards (#33).

    `api` maps "models/<id>" or "datasets/<id>" to an item (see hf_item), and "models?<query>" or
    "datasets?<query>" to the list a search finds. As from the real API, an item has only the fields asked
    for with expand[], and its id, and asking for a dataset's pipeline_tag is refused with a 400.
    `cards` maps "<id>" or "datasets/<id>" to a card's text. Whatever isn't there answers 404, and an int
    answers with that HTTP status. `requests` lists what was asked for, in order, by those same keys.
    """

    CARD_PATH = "/raw/main/README.md"

    def __init__(self, api=None, cards=None):
        self.api, self.cards, self.requests = api or {}, cards or {}, []

    def __call__(self, url, params=None, timeout=None, **kwargs):
        prefix = "https://huggingface.co/"
        if not url.startswith(prefix) or kwargs:  # such as GitHub's headers=, which a TypeError would hide
            raise UnexpectedCall(f"unexpected HTTP GET: {url}")
        path = url[len(prefix):]
        if path.endswith(self.CARD_PATH):
            key = path[: -len(self.CARD_PATH)]
            answer = self.cards.get(key, 404)
        else:
            if not path.startswith("api/"):
                raise UnexpectedCall(f"unexpected HTTP GET: {url}")
            key = path[len("api/"):] + (f"?{params['search']}" if "search" in params else "")
            fields = {"id", *params["expand[]"]}
            answer = self.api.get(key, 404)
            if key.startswith("datasets") and "pipeline_tag" in fields:
                answer = 400
            elif not isinstance(answer, int):
                items = answer if isinstance(answer, list) else [answer]
                items = [{name: value for name, value in item.items() if name in fields} for item in items]
                answer = json.dumps(items if isinstance(answer, list) else items[0])
        self.requests.append(key)
        response = ur.requests.Response()
        response.status_code = answer if isinstance(answer, int) else 200
        response._content = ("error" if isinstance(answer, int) else answer).encode("utf-8")
        response.encoding = "utf-8"
        return response


class TestMetadataRefreshAndDedupe(unittest.TestCase):
    """Offline tests for the metadata refresh in a run (#24) and cross-category dedupe (#25)."""

    TOKEN_HEADERS = {"Authorization": "Bearer test-token"}
    # Uncurated, this description is classified as Statistical Arbitrage, which comes before the
    # curated category (Risk Modeling) in category order, so a tie in dedupe would keep that copy.
    ARB_DESC = "Statistical arbitrage and pairs trading research toolkit"
    CURATED_UNDER_OLD_NAME = {"old-owner/arbkit": {"category": "Risk Modeling"}}

    def setUp(self):
        for patcher in (
            mock.patch.object(ur.time, "sleep", lambda *_: None),
            # Any real network call is a test failure.
            mock.patch.object(ur.requests, "get", side_effect=UnexpectedCall("unexpected HTTP GET")),
            mock.patch.object(ur.requests, "post", side_effect=UnexpectedCall("unexpected HTTP POST")),
        ):
            patcher.start()
            self.addCleanup(patcher.stop)

    def test_refreshed_archived_repo_is_rejected(self):
        fake = FakeGraphQL({"some/archived": gql_node(7, "some/archived", archived=True)})
        with mock.patch.object(ur.requests, "post", fake):
            kept, _ = gm.refresh_github_records([saved_record("some/archived")], self.TOKEN_HEADERS)
        self.assertTrue(ur.is_bad_repo(kept[0], {}))

    def test_a_repo_that_took_a_curated_name_is_left_out(self):
        """A GitHub repo under a curated name is the curated repo only if it has the id curated for the name. Another
        repo that took the name is left out, since the curated treatment would skip its checks. A repo without an id,
        or under a name curated without one, can't be told apart, so it's treated as curated (#44)."""
        curated, curated_ids = {"foo/bar": "Risk Modeling", "owner/no-id": "Backtesting"}, {"foo/bar": 1}
        # No stars and no description: the checks would reject it, so only the curated treatment lets it in.
        other = dict(saved_record("Foo/Bar", id=2), stars=0, stargazers_count=0, description="")
        self.assertTrue(ur.has_taken_curated_name(other, curated_ids))
        self.assertTrue(ur.is_bad_repo(other, curated, curated_ids))
        self.assertFalse(ur.is_bad_repo(dict(other, id=1), curated, curated_ids))
        self.assertFalse(ur.is_bad_repo({key: value for key, value in other.items() if key != "id"}, curated,
                                        curated_ids))
        elsewhere = dict(other, full_name="owner/no-id", html_url="https://github.com/owner/no-id")
        self.assertFalse(ur.is_bad_repo(elsewhere, curated, curated_ids))
        self.assertFalse(ur.is_bad_repo(other, curated))

    def test_a_repo_with_a_curated_id_is_curated_under_its_current_name(self):
        """A GitHub repo with a curated id, under a name its entry doesn't use, gets the entry's section and id under
        that name, even from a saved record this run couldn't refresh. A record with another id, with none, or with
        True for one, gets nothing, as does one that isn't a GitHub repo, one without a name, or one whose id is
        curated by an entry that names no section. So does a record under a name the refresh found another repo under,
        or one another record has claimed this run: the name may be another repo's now. A name with an entry of its
        own keeps it, and its id (#44)."""
        curated, curated_names = {"foo/bar": "Risk Modeling", "mine/bar": "Backtesting"}, {1: "foo/bar", 3: "id/only"}
        curated_ids = {"foo/bar": 1, "mine/bar": 4}
        hugging_face = dict(saved_record("hf/bar", id=1), type="huggingface", html_url="https://huggingface.co/hf/bar")
        for record in (saved_record("other/bar", id=2), saved_record("no/id"), saved_record("flag/bar", id=True),
                       hugging_face, dict(saved_record("gone/bar", id=1), full_name=None), saved_record("x/y", id=3),
                       saved_record("mine/bar", id=1), saved_record("taken/bar", id=1, _cached=True, _name_reused=True),
                       saved_record("Claimed/Bar", id=1)):
            self.assertFalse(ur.curate_by_id(record, curated, curated_names, curated_ids, {"claimed/bar"}))
        self.assertEqual(curated, {"foo/bar": "Risk Modeling", "mine/bar": "Backtesting"})
        self.assertEqual(curated_ids, {"foo/bar": 1, "mine/bar": 4})
        self.assertTrue(ur.curate_by_id(saved_record("New-Owner/Bar", id=1, _cached=True), curated, curated_names,
                                        curated_ids, {"claimed/bar"}))
        self.assertEqual(curated, {"foo/bar": "Risk Modeling", "mine/bar": "Backtesting",
                                   "new-owner/bar": "Risk Modeling"})
        self.assertEqual(curated_ids, {"foo/bar": 1, "mine/bar": 4, "new-owner/bar": 1})

    def test_dedupe_matches_renamed_repo_by_id_across_categories(self):
        stale = saved_record("YichengYang-Ethan/oracle3", id=5, _cached=True)
        fresh = saved_record("YichengYang-Ethan/oracle3-prediction-market-agent", id=5)
        grouped = {
            "Academic Resources": {stale["html_url"]: stale},
            "Statistical Arbitrage": {fresh["html_url"]: fresh},
        }
        deduped = ur.dedupe_repositories(grouped)
        self.assertEqual(deduped["Academic Resources"], {})
        self.assertEqual(list(deduped["Statistical Arbitrage"].values()), [fresh])

    def test_dedupe_matches_record_without_id_by_name(self):
        legacy = saved_record("foo/bar", _cached=True)  # saved before ids were stored
        fresh = saved_record("Foo/Bar", id=9)
        grouped = {"Backtesting": {legacy["html_url"]: legacy}, "Utilities": {fresh["html_url"]: fresh}}
        deduped = ur.dedupe_repositories(grouped)
        self.assertEqual(sum(len(repos) for repos in deduped.values()), 1)
        self.assertIn(fresh["html_url"], deduped["Utilities"])

    def test_dedupe_prefers_public_category_and_keeps_distinct_resources(self):
        repo = saved_record("x/y", id=3)
        paper_a = {"type": "paper", "full_name": "Paper A", "html_url": "https://arxiv.org/abs/2401.00001"}
        paper_b = {"type": "paper", "full_name": "Paper B", "html_url": "https://arxiv.org/abs/2401.00002"}
        grouped = {
            "Candidates to Review": {repo["html_url"]: repo},
            "Backtesting": {repo["html_url"]: dict(repo)},
            "Research Papers & Articles": {paper_a["html_url"]: paper_a, paper_b["html_url"]: paper_b},
        }
        deduped = ur.dedupe_repositories(grouped)
        self.assertEqual(deduped["Candidates to Review"], {})
        self.assertEqual(len(deduped["Backtesting"]), 1)
        self.assertEqual(len(deduped["Research Papers & Articles"]), 2)

    def run_collect(self, data, curated, seeds, headers, table=None, rest=None, candidates=None, skip_search=True,
                    pinned=(), keywords=()):
        """Run collect_repositories() against temp files with all network stubbed.

        `table` answers GraphQL lookups (see FakeGraphQL). `rest` maps lower-case "owner/repo" to
        what fetch_repo_metadata returns, None for a lookup that fails; any other REST lookup fails the
        test. `candidates` is the saved candidates list (data/candidates_to_review.json), `pinned` the
        arXiv ids in data/pinned_papers.txt, and `keywords` the Scholar keywords in data/scholar_keywords.txt.
        """
        def fake_fetch_repo_metadata(owner, repo, _headers):
            name = f"{owner}/{repo}".lower()
            if name not in (rest or {}):
                raise UnexpectedCall(f"unexpected REST lookup: {name}")
            return None if rest[name] is None else dict(rest[name])

        tmp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(tmp_dir.cleanup)
        tmp = Path(tmp_dir.name)
        (tmp / "github_repos.json").write_text(json.dumps(data), encoding="utf-8")
        (tmp / "candidates.json").write_text(json.dumps(candidates or []), encoding="utf-8")
        (tmp / "curated.json").write_text(json.dumps(curated), encoding="utf-8")
        (tmp / "seed_sources.txt").write_text("\n".join(seeds) + "\n", encoding="utf-8")
        (tmp / "pinned_papers.txt").write_text("".join(f"{arxiv_id}\n" for arxiv_id in pinned), encoding="utf-8")
        (tmp / "scholar_keywords.txt").write_text("".join(f"{keyword}\n" for keyword in keywords), encoding="utf-8")
        fake = FakeGraphQL(table or {})
        for patcher in (
            mock.patch.object(ur, "DATA_PATH", tmp / "github_repos.json"),
            mock.patch.object(ur, "CANDIDATES_JSON_PATH", tmp / "candidates.json"),
            mock.patch.object(ur, "CANDIDATES_MD_PATH", tmp / "candidates.md"),
            mock.patch.object(ur, "CURATED_MAPPINGS_PATH", tmp / "curated.json"),
            mock.patch.object(ur, "SEED_SOURCES_PATH", tmp / "seed_sources.txt"),
            mock.patch.object(ur, "PINNED_PAPERS_PATH", tmp / "pinned_papers.txt"),
            mock.patch.object(ur, "SCHOLAR_KEYWORDS_PATH", tmp / "scholar_keywords.txt"),
            mock.patch.object(ur, "github_headers", lambda: dict(headers)),
            mock.patch.object(ur.requests, "post", fake),
            mock.patch.object(ur, "fetch_repo_metadata", fake_fetch_repo_metadata),
        ):
            patcher.start()
            self.addCleanup(patcher.stop)
        return ur.collect_repositories(skip_search=skip_search), fake

    def collect_with_discovery(self, data, curated, table, rest, search=(), seeds=(), readme="", by_id=None,
                               save=False):
        """run_collect() with a token, the searches finding `search`, each of the seed lists `seeds` linking what
        `readme` does, and GitHub's lookups by id answering from `by_id` (see FakeRestById), or by `by_id` itself if
        it's a FakeRestById. With `save`, the run's data is saved, as the script saves it. Returns what is listed, as
        sorted (section, name, id) rows, the READMEs read, and the run's log."""
        keys = {"GITHUB_TOKEN": "test-token", "SERPAPI_KEY": None}
        readmes = []

        def fetch_readme_text(owner, repo, headers):
            readmes.append(f"{owner}/{repo}")
            return readme

        with (
            mock.patch.object(ur, "get_api_key", keys.get),
            mock.patch.object(ur, "search_repositories", lambda query, headers: [dict(repo) for repo in search]),
            mock.patch.object(ur, "fetch_readme_text", fetch_readme_text),
            mock.patch.object(ur, "fetch_huggingface_search", lambda query, is_dataset=False: []),
            mock.patch.object(ur.requests, "get",
                              by_id if isinstance(by_id, FakeRestById) else FakeRestById(by_id or {})),
            contextlib.redirect_stderr(io.StringIO()) as log,
        ):
            final, _ = self.run_collect(data, curated, [f"https://github.com/{name}" for name in seeds],
                                        self.TOKEN_HEADERS, table, rest=rest, skip_search=False)
            if save:
                ur.save_data(final)
        listed = sorted((cat, r["full_name"], r.get("id")) for cat, repos in final.items() for r in repos)
        return listed, readmes, log.getvalue()

    def test_collect_refreshes_and_lists_each_repo_once(self):
        openbb_desc = "Open Data Platform for analysts, quants and AI agents."
        interview_desc = "Quant interview questions: statistics, factor and alpha strategies"
        data = {
            "Data and Feeds": [
                saved_record("OpenBB-finance/OpenBB", description=openbb_desc, stars=73000),
                saved_record("openbq-org/OpenBB", description=openbb_desc, stars=75000),
            ],
            "Alpha Research": [saved_record("SoYuCry/awesome-quant-interview", description=interview_desc)],
            "Source Lists": [saved_record("SoYuCry/awesome-quant-interview", description=interview_desc)],
            "Brokerage & Exchange APIs (Execution Frameworks)": [saved_record("ghost/Universal-Trading-Bot")],
        }
        openbb_now = gql_node(42, "openbq-org/OpenBB", stars=76000, forks=7900, description=openbb_desc)
        table = {
            "openbb-finance/openbb": openbb_now,
            "openbq-org/openbb": openbb_now,
            "soyucry/awesome-quant-interview": gql_node(77, "SoYuCry/awesome-quant-interview", 930, 110, description=interview_desc),
            "ghost/universal-trading-bot": None,
        }
        final, fake = self.run_collect(
            data,
            curated={"OpenBB-finance/OpenBB": {"category": "Data and Feeds"}},
            seeds=["https://github.com/SoYuCry/awesome-quant-interview"],
            headers=self.TOKEN_HEADERS,
            table=table,
        )
        self.assertEqual(fake.calls, 1)
        listed = [(cat, r["full_name"]) for cat, repos in final.items() for r in repos]
        self.assertEqual(sorted(listed), [
            ("Data and Feeds", "openbq-org/OpenBB"),
            ("Source Lists", "SoYuCry/awesome-quant-interview"),
        ])
        openbb = final["Data and Feeds"][0]
        self.assertEqual((openbb["stargazers_count"], openbb["forks_count"], openbb["id"]), (76000, 7900, 42))

        ur.save_data(final)
        saved = json.loads(ur.DATA_PATH.read_text(encoding="utf-8"))
        self.assertEqual(saved["Data and Feeds"][0]["id"], 42)
        self.assertEqual(saved["Data and Feeds"][0]["forks"], 7900)

    def test_seed_lists_stay_in_source_lists_without_token(self):
        data = {
            "Alpha Research": [saved_record("SoYuCry/awesome-quant-interview",
                                            description="Quant interview questions: factor and alpha strategies")],
            "Source Lists": [saved_record("sia-zhang/awesome-quant", stars=10, stargazers_count=10,
                                          description="a list of deep learning model on financial data")],
        }
        final, fake = self.run_collect(
            data,
            curated={},
            seeds=["https://github.com/SoYuCry/awesome-quant-interview", "https://github.com/sia-zhang/awesome-quant"],
            headers={},
        )
        self.assertEqual(fake.calls, 0)
        self.assertEqual(sorted(r["full_name"] for r in final["Source Lists"]),
                         ["SoYuCry/awesome-quant-interview", "sia-zhang/awesome-quant"])
        self.assertEqual(final["Alpha Research"], [])

    def test_collect_lists_repo_saved_under_two_names_once_without_token(self):
        # Nothing is refreshed without a token, so only the dedupe pass can tell these are one repo.
        data = {
            "Academic Resources": [saved_record("YichengYang-Ethan/oracle3", id=5)],
            "Statistical Arbitrage": [saved_record("YichengYang-Ethan/oracle3-prediction-market-agent", id=5)],
        }
        final, fake = self.run_collect(data, curated={}, seeds=[], headers={})
        self.assertEqual(fake.calls, 0)
        self.assertEqual([r["id"] for repos in final.values() for r in repos], [5])

    def test_collect_loads_and_refreshes_saved_candidates(self):
        # The candidates file is a plain list, and candidates saved before ids and types were stored have neither.
        desc = "Systematic Trading in python"  # a real candidate's description: relevant, but no category keyword
        self.assertEqual(ur.classify_repo({"full_name": "cand/tool", "description": desc}, {}), "Candidates to Review")
        candidate = saved_record("cand/tool", description=desc)
        del candidate["type"]
        final, fake = self.run_collect({}, curated={}, seeds=[], headers=self.TOKEN_HEADERS,
                                       table={"cand/tool": gql_node(55, "cand/tool", description=desc)},
                                       candidates=[candidate])
        self.assertEqual(fake.calls, 1)
        listed = [(cat, r["full_name"], r["id"], r["type"]) for cat, repos in final.items() for r in repos]
        self.assertEqual(listed, [("Candidates to Review", "cand/tool", 55, "github")])

    def test_saved_topics_are_read_on_a_run_without_a_token(self):
        """A run that can't refresh repos classifies them on their saved topics (#51)."""
        desc = "Python wrapper for an unofficial Yahoo Finance API"  # a real candidate's: no section's keywords
        candidate = saved_record("dpguthrie/yahooquery", description=desc, topics=["market-data", "stock-data"])
        final, fake = self.run_collect({}, curated={}, seeds=[], headers={}, candidates=[candidate])
        self.assertEqual(fake.calls, 0)
        listed = [(cat, r["full_name"]) for cat, repos in final.items() for r in repos]
        self.assertEqual(listed, [("Data and Feeds", "dpguthrie/yahooquery")])

    def test_curated_category_survives_rename_across_runs(self):
        self.assertEqual(ur.classify_repo({"full_name": "new-owner/arbkit", "description": self.ARB_DESC}, {}),
                         "Statistical Arbitrage")
        node = gql_node(1, "new-owner/arbkit", stars=500, forks=50, description=self.ARB_DESC)
        table = {"old-owner/arbkit": node, "new-owner/arbkit": node}
        data = {"Risk Modeling": [saved_record("old-owner/arbkit", description=self.ARB_DESC)]}

        first, _ = self.run_collect(data, self.CURATED_UNDER_OLD_NAME, [], self.TOKEN_HEADERS, table)
        ur.save_data(first)
        # Run 2 loads what run 1 saved, which already has the new name.
        second, _ = self.run_collect(json.loads(ur.DATA_PATH.read_text(encoding="utf-8")),
                                     self.CURATED_UNDER_OLD_NAME, [], self.TOKEN_HEADERS, table)
        for final in (first, second):
            listed = [(cat, r["full_name"]) for cat, repos in final.items() for r in repos]
            self.assertEqual(listed, [("Risk Modeling", "new-owner/arbkit")])

    def test_curated_rename_without_token_resolved_by_curated_pass(self):
        # No token, so the saved entry (already under the new name) is not refreshed and lands in
        # Statistical Arbitrage by keywords. The curated pass fetches the old curated name over REST.
        # That fresh copy has too few stars for the generic checks, so it needs the curated pin
        # carried over to the new name, and dedupe must keep it over the stale saved copy.
        self.assertEqual(ur.classify_repo({"full_name": "new-owner/arbkit", "description": self.ARB_DESC}, {}),
                         "Statistical Arbitrage")
        rest_meta = gm.graphql_repo_to_record(gql_node(1, "new-owner/arbkit", stars=15, forks=2, description=self.ARB_DESC))
        self.assertTrue(ur.is_bad_repo(rest_meta, {}))
        final, fake = self.run_collect(
            {"Statistical Arbitrage": [saved_record("new-owner/arbkit", id=1, description=self.ARB_DESC)]},
            curated=self.CURATED_UNDER_OLD_NAME,
            seeds=[],
            headers={},
            rest={"old-owner/arbkit": rest_meta},
        )
        self.assertEqual(fake.calls, 0)
        listed = [(cat, r["full_name"]) for cat, repos in final.items() for r in repos]
        self.assertEqual(listed, [("Risk Modeling", "new-owner/arbkit")])

    def test_a_curated_repo_saved_under_its_new_name_is_found_by_its_curated_id(self):
        """On a run whose lookups of a curated repo's old name fail, nothing ties the new name it's saved under to its
        entry but its curated id. That's enough, whether or not the lookup of the new name works, as when the GraphQL
        batch that holds both names fails: the repo keeps its section, and its place in a full one, though it has too
        few stars for the checks the curated treatment skips (#44)."""
        engines = [f"big/engine{i}" for i in range(ur.CATEGORY_LIMIT)]
        table = {name: gql_node(100 + i, name, stars=5000 + i) for i, name in enumerate(engines)}
        table["old-owner/arbkit"] = "ERROR"
        data = {"Backtesting": [saved_record(name, id=100 + i) for i, name in enumerate(engines)]
                + [saved_record("new-owner/arbkit", id=1, stars=15, stargazers_count=15, description=self.ARB_DESC)]}
        self.assertTrue(ur.is_bad_repo(data["Backtesting"][-1], {}))
        for case, answer in (("the new name's lookup works",
                              gql_node(1, "new-owner/arbkit", stars=15, description=self.ARB_DESC)),
                             ("the new name's lookup fails too", "ERROR")):
            # The failed lookups' warning goes to the log, not to the test run's.
            with self.subTest(case), contextlib.redirect_stderr(io.StringIO()):
                final, _ = self.run_collect(data, {"old-owner/arbkit": {"category": "Backtesting", "id": 1}}, [],
                                            self.TOKEN_HEADERS, {**table, "new-owner/arbkit": answer},
                                            rest={"old-owner/arbkit": None})
                # The section keeps the curated repo, last by score, and drops its weakest other repo.
                self.assertEqual([r["full_name"] for r in final["Backtesting"]],
                                 list(reversed(engines[1:])) + ["new-owner/arbkit"])
                self.assertEqual([cat for cat, repos in final.items() if repos], ["Backtesting"])

    def test_a_curated_repo_found_under_its_new_name_by_a_search_or_a_seed_list_keeps_its_section(self):
        """On a run whose lookup of a curated repo's old name fails, a search or a seed list that finds the repo under
        its new name knows it by its curated id. The copy it finds is fresher than the one saved under the old name, so
        it's the one listed, and it's listed in the repo's section, not where its description would file it, though it
        has too few stars for the checks the curated treatment skips (#44)."""
        seed_meta = {"full_name": self.SEED, "html_url": f"https://github.com/{self.SEED}", "id": 3,
                     "description": "A curated list of quant trading resources", "stargazers_count": 900}
        table = {"old-owner/arbkit": "ERROR", "owner/engine": gql_node(5, "owner/engine"),
                 "new-owner/arbkit": gql_node(1, "new-owner/arbkit", stars=15, description=self.ARB_DESC)}
        found = [rest_repo(1, "new-owner/arbkit", stars=15, description=self.ARB_DESC)]
        self.assertTrue(ur.is_bad_repo(gm.rest_repo_to_record(found[0]), {}))
        keys = {"GITHUB_TOKEN": "test-token", "SERPAPI_KEY": None}
        for case, search, seeds in (("search", found, []), ("seed list", [], [self.SEED])):
            with (
                self.subTest(case),
                mock.patch.object(ur, "get_api_key", keys.get),
                mock.patch.object(ur, "search_repositories",
                                  lambda query, headers, search=search: [dict(repo) for repo in search]),
                mock.patch.object(ur, "fetch_readme_text",
                                  lambda owner, repo, headers: "- [Arbkit](https://github.com/new-owner/arbkit)"),
                mock.patch.object(ur, "fetch_huggingface_search", lambda query, is_dataset=False: []),
                contextlib.redirect_stderr(io.StringIO()),
            ):
                final, _ = self.run_collect(
                    {"Risk Modeling": [saved_record("old-owner/arbkit", id=1, description=self.ARB_DESC)],
                     "Backtesting": [saved_record("owner/engine", id=5)]},
                    curated={"old-owner/arbkit": {"category": "Risk Modeling", "id": 1}},
                    seeds=[f"https://github.com/{name}" for name in seeds],
                    headers=self.TOKEN_HEADERS,
                    table=table,
                    rest={self.SEED: seed_meta},
                    skip_search=False,
                )
                listed = sorted((cat, r["full_name"]) for cat, repos in final.items() for r in repos)
                self.assertEqual(listed, sorted([("Backtesting", "owner/engine"), ("Risk Modeling", "new-owner/arbkit")]
                                                + [("Source Lists", name) for name in seeds]))

    def test_collect_lists_the_curated_repo_not_the_one_now_under_its_name(self):
        """On the run that finds another repo under a curated repo's saved name, the curated repo keeps its section
        under its new name, and the other repo isn't listed there, or looked up by that name (#44)."""
        self.assertEqual(ur.classify_repo({"full_name": "foo/bar-legacy", "description": self.ARB_DESC}, {}),
                         "Statistical Arbitrage")
        data = {"Risk Modeling": [saved_record("foo/bar", id=1, description=self.ARB_DESC)]}
        table = {"foo/bar": gql_node(2, "foo/bar", description="Another repo, created under the old name")}
        by_id = FakeRestById({1: rest_repo(1, "foo/bar-legacy", description=self.ARB_DESC)})
        # run_collect's REST lookup by name fails the test, so the curated pass mustn't look foo/bar up.
        with mock.patch.object(ur.requests, "get", by_id), contextlib.redirect_stderr(io.StringIO()):
            final, _ = self.run_collect(data, {"foo/bar": {"category": "Risk Modeling"}}, [], self.TOKEN_HEADERS, table)
        listed = [(cat, r["full_name"], r["id"]) for cat, repos in final.items() for r in repos]
        self.assertEqual(listed, [("Risk Modeling", "foo/bar-legacy", 1)])
        self.assertEqual(by_id.ids, [1])

    def test_a_curated_id_keeps_the_curated_repo_in_its_section_on_later_runs(self):
        """With its id curated, a repo renamed after another repo took its old name keeps its section on every run,
        not only on the run that finds the name taken, and the other repo isn't listed, or looked up by name. Each run
        warns that the entry still has the old name (#44)."""
        curated = {"foo/bar": {"category": "Risk Modeling", "id": 1}}
        data = {"Risk Modeling": [saved_record("foo/bar", id=1, description=self.ARB_DESC)]}
        table = {
            "foo/bar": gql_node(2, "foo/bar", description="Another repo, created under the old name"),
            "foo/bar-legacy": gql_node(1, "foo/bar-legacy", description=self.ARB_DESC),
        }
        by_id = FakeRestById({1: rest_repo(1, "foo/bar-legacy", description=self.ARB_DESC)})
        with mock.patch.object(ur.requests, "get", by_id), contextlib.redirect_stderr(io.StringIO()) as log:
            first, _ = self.run_collect(data, curated, [], self.TOKEN_HEADERS, table)
            ur.save_data(first)
            # Run 2 loads what run 1 saved, which has the curated repo under its new name.
            second, _ = self.run_collect(json.loads(ur.DATA_PATH.read_text(encoding="utf-8")), curated, [],
                                         self.TOKEN_HEADERS, table)
        for final in (first, second):
            listed = [(cat, r["full_name"], r["id"]) for cat, repos in final.items() for r in repos]
            self.assertEqual(listed, [("Risk Modeling", "foo/bar-legacy", 1)])
        self.assertEqual(by_id.ids, [1, 1])
        self.assertEqual(log.getvalue().count("::warning::Curated name foo/bar now belongs to repo id 2"), 2)

    def test_a_curated_id_keeps_the_curated_repo_in_its_section_when_its_lookup_by_id_fails(self):
        """On a later run whose lookup by id fails, so the refresh can't follow the curated name to the curated repo,
        the repo, saved under its new name, keeps its section by its id. The repo now under the curated name isn't
        listed, and the curated pass warns (#44)."""
        data = {"Risk Modeling": [saved_record("foo/bar-legacy", id=1, description=self.ARB_DESC)]}
        table = {
            "foo/bar": gql_node(2, "foo/bar", description="Another repo, created under the old name"),
            "foo/bar-legacy": gql_node(1, "foo/bar-legacy", description=self.ARB_DESC),
        }
        by_id = FakeRestById({1: 500})
        with mock.patch.object(ur.requests, "get", by_id), contextlib.redirect_stderr(io.StringIO()) as log:
            final, _ = self.run_collect(data, {"foo/bar": {"category": "Risk Modeling", "id": 1}}, [],
                                        self.TOKEN_HEADERS, table,
                                        rest={"foo/bar": gm.graphql_repo_to_record(table["foo/bar"])})
        listed = [(cat, r["full_name"], r["id"]) for cat, repos in final.items() for r in repos]
        self.assertEqual(listed, [("Risk Modeling", "foo/bar-legacy", 1)])
        self.assertEqual(by_id.ids, [1])
        self.assertIn("lookup by id failed for foo/bar (id 1)", log.getvalue())
        self.assertIn("::warning::Curated name foo/bar now belongs to another repo", log.getvalue())

    def test_a_repo_that_took_a_curated_name_and_renamed_itself_isnt_listed_in_its_place(self):
        """The curated pass looks up a curated name the refresh couldn't follow to the curated repo, and GitHub can
        answer with a repo that took the name and has since renamed itself. That repo isn't curated under its new
        name: it isn't listed, though only the curated treatment would let it in, and the run warns (#44)."""
        data = {"Risk Modeling": [saved_record("foo/bar-legacy", id=1, description=self.ARB_DESC)]}
        table = {
            "foo/bar": gql_node(2, "foo/todo", stars=0, description="A todo list app for teams"),
            "foo/bar-legacy": gql_node(1, "foo/bar-legacy", description=self.ARB_DESC),
        }
        taker = gm.graphql_repo_to_record(table["foo/bar"])
        self.assertTrue(ur.is_bad_repo(taker, {}))
        with (
            mock.patch.object(ur.requests, "get", FakeRestById({1: 500})),
            contextlib.redirect_stderr(io.StringIO()) as log,
        ):
            final, _ = self.run_collect(data, {"foo/bar": {"category": "Risk Modeling", "id": 1}}, [],
                                        self.TOKEN_HEADERS, table, rest={"foo/bar": taker})
        listed = [(cat, r["full_name"], r["id"]) for cat, repos in final.items() for r in repos]
        self.assertEqual(listed, [("Risk Modeling", "foo/bar-legacy", 1)])
        self.assertIn("::warning::Curated name foo/bar now belongs to another repo", log.getvalue())

    def test_a_name_curated_by_a_records_id_isnt_curated_for_another_repos_record_under_it(self):
        """A curated repo's record, refreshed under its new name, can share that name with another repo's record: one
        saved under the name before the curated repo took it, which keeps the saved data when the refresh can't look
        it up by its saved id. The name is curated with the curated repo's id, so the other record isn't treated as
        curated, or listed in place of the curated repo (#44)."""
        moved = gql_node(1, "a/new", stars=400, description=self.ARB_DESC)
        data = {"Risk Modeling": [saved_record("w/mid", id=1, description=self.ARB_DESC)],
                "Backtesting": [saved_record("a/new", id=9, stars=3, stargazers_count=3,
                                             description="Telegram pump signals bot")]}
        with (
            mock.patch.object(ur.requests, "get", FakeRestById({9: 500})),
            contextlib.redirect_stderr(io.StringIO()),
        ):
            final, _ = self.run_collect(data, {"a/old": {"category": "Risk Modeling", "id": 1}}, [],
                                        self.TOKEN_HEADERS, {"a/old": "ERROR", "w/mid": moved, "a/new": moved},
                                        rest={"a/old": None})
        listed = [(cat, r["full_name"], r["id"]) for cat, repos in final.items() for r in repos]
        self.assertEqual(listed, [("Risk Modeling", "a/new", 1)])

    def test_another_repos_stale_record_under_a_curated_repos_new_name_isnt_listed_in_its_place(self):
        """The refresh can follow a curated repo's rename to a name another repo was saved under, and fail to look that
        repo up by its saved id, so its record keeps the saved data, name included. The new name is curated with the
        curated id, so that record isn't treated as curated: the curated pass looks the curated repo up under its new
        name, and it's the one listed in its section (#44)."""
        moved = gql_node(1, "a/new", stars=400, description=self.ARB_DESC)
        stale = saved_record("a/new", id=9, stars=3, stargazers_count=3, description="Telegram pump signals bot")
        self.assertTrue(ur.is_bad_repo(stale, {}))
        with (
            mock.patch.object(ur.requests, "get", FakeRestById({9: 500})),
            contextlib.redirect_stderr(io.StringIO()),
        ):
            final, _ = self.run_collect({"Backtesting": [stale]}, {"a/old": {"category": "Risk Modeling", "id": 1}},
                                        [], self.TOKEN_HEADERS, {"a/old": moved, "a/new": moved},
                                        rest={"a/new": gm.graphql_repo_to_record(moved)})
        listed = [(cat, r["full_name"], r["id"]) for cat, repos in final.items() for r in repos]
        self.assertEqual(listed, [("Risk Modeling", "a/new", 1)])

    def test_a_saved_name_the_refresh_found_another_repo_under_isnt_curated_by_the_curated_id(self):
        """A curated repo's record, saved under a name the repo has since left for another repo to take, keeps the
        saved data when the refresh can't look the curated repo up by its id. Its name isn't curated by its id: the
        repo that has the name now, found by a search, is listed by its own merits, and the record isn't listed,
        whether or not the curated pass finds the curated repo under its new name, and whether or not the record
        would pass the checks on its own. If the refresh finds the curated repo under its curated name, the record
        takes that answer, and the repo is listed under its new name, whether or not the curated pass finds it (#44)."""
        moved_node = gql_node(1, "c/new", stars=5, description=self.ARB_DESC)
        moved = gm.graphql_repo_to_record(moved_node)
        keys = {"GITHUB_TOKEN": "test-token", "SERPAPI_KEY": None}
        engine = [("Backtesting", "owner/engine", 5)]
        both = engine + [("Backtesting", "c/mid", 7), ("Risk Modeling", "c/new", 1)]
        for (refresh, old_node, name), (case, found, expected), stars in itertools.product(
            (("the refresh finds the curated repo", moved_node, "c/new"),
             ("the refresh's lookup of the curated name fails", "ERROR", "c/old")),
            (("the curated pass finds the curated repo", moved, both),
             ("the curated pass finds nothing", None, None)),
            (5, 400),
        ):
            expected = sorted(expected or (both if old_node != "ERROR" else engine + [("Backtesting", "c/mid", 7)]))
            table = {"c/mid": gql_node(7, "c/mid"), "c/old": old_node, "owner/engine": gql_node(5, "owner/engine")}
            data = {"Risk Modeling": [saved_record("c/mid", id=1, stars=stars, stargazers_count=stars,
                                                   description=self.ARB_DESC)],
                    "Backtesting": [saved_record("owner/engine", id=5)]}
            with (
                self.subTest(refresh, curated_pass=case, stars=stars),
                mock.patch.object(ur, "get_api_key", keys.get),
                mock.patch.object(ur, "search_repositories", lambda query, headers: [rest_repo(7, "c/mid")]),
                mock.patch.object(ur, "fetch_huggingface_search", lambda query, is_dataset=False: []),
                mock.patch.object(ur.requests, "get", FakeRestById({1: 500})),
                contextlib.redirect_stderr(io.StringIO()),
            ):
                final, _ = self.run_collect(data, {"c/old": {"category": "Risk Modeling", "id": 1}}, [],
                                            self.TOKEN_HEADERS, table, rest={name: found}, skip_search=False)
                listed = sorted((cat, r["full_name"], r["id"]) for cat, repos in final.items() for r in repos)
                self.assertEqual(listed, expected)

    def test_a_search_or_a_seed_link_doesnt_curate_a_name_another_record_has_claimed(self):
        """A saved record keeps a name its repo has left when the refresh can't look the repo up by its saved id, and
        the curated repo can have taken the name since. A search, or a seed list's link to another of the curated
        repo's old names, that finds the curated repo under that name doesn't curate it: the record already listed
        under it would be pinned with it, here at the cost of the weakest other repo of a full section. Nor does the
        curated pass's lookup of the curated name, which finds the repo under its new name: the curated repo is listed
        in its section, by its curated id, and the other repo's record isn't; it's kept in Candidates to Review, so the
        next run looks it up again. A seed list's link that finds the curated repo files it in its section too (#44)."""
        engines = [f"big/engine{i}" for i in range(ur.CATEGORY_LIMIT)]
        table = {name: gql_node(100 + i, name, stars=5000 + i) for i, name in enumerate(engines)}
        moved = gql_node(1, "a/new", stars=400, description=self.ARB_DESC)
        table.update({"a/old": "ERROR", "a/new": moved, "a/older": moved})
        data = {"Backtesting": [saved_record(name, id=100 + i) for i, name in enumerate(engines)]
                + [saved_record("a/new", id=9, stars=30, stargazers_count=30)]}
        seed_meta = {"full_name": self.SEED, "html_url": f"https://github.com/{self.SEED}", "id": 3,
                     "description": "A curated list of quant trading resources", "stargazers_count": 900}
        found = [rest_repo(1, "a/new", stars=400, description=self.ARB_DESC)]
        keys = {"GITHUB_TOKEN": "test-token", "SERPAPI_KEY": None}
        for (case, search, seeds, by_seed_list), (lookup, by_curated_pass) in itertools.product(
            (("search", found, [], False), ("seed list", [], [self.SEED], True)),
            (("fails", None), ("finds the curated repo", gm.graphql_repo_to_record(moved))),
        ):
            with (
                self.subTest(case, curated_lookup=lookup),
                mock.patch.object(ur, "get_api_key", keys.get),
                mock.patch.object(ur, "search_repositories",
                                  lambda query, headers, search=search: [dict(repo) for repo in search]),
                mock.patch.object(ur, "fetch_readme_text",
                                  lambda owner, repo, headers: "- [Arbkit](https://github.com/a/older)"),
                mock.patch.object(ur, "fetch_huggingface_search", lambda query, is_dataset=False: []),
                mock.patch.object(ur.requests, "get", FakeRestById({9: 500})),
                contextlib.redirect_stderr(io.StringIO()),
            ):
                final, _ = self.run_collect(data, {"a/old": {"category": "Risk Modeling", "id": 1}},
                                            [f"https://github.com/{name}" for name in seeds], self.TOKEN_HEADERS,
                                            table, rest={"a/old": by_curated_pass, self.SEED: seed_meta},
                                            skip_search=False)
                self.assertEqual([r["full_name"] for r in final["Backtesting"]], list(reversed(engines)))
                if by_seed_list or by_curated_pass:
                    listed = sorted((cat, r["full_name"], r["id"]) for cat, repos in final.items() for r in repos
                                    if r["html_url"] == "https://github.com/a/new")
                    kept = [("Candidates to Review", "a/new", 9)] if by_curated_pass else []
                    self.assertEqual(listed, kept + [("Risk Modeling", "a/new", 1)])

    def test_a_curated_repos_new_name_doesnt_pass_its_section_on_to_the_repo_that_left_it(self):
        """A curated repo can be renamed to a name another repo left when it renamed itself. The refresh follows both
        renames, and only the curated repo gets the curated section: the other repo is listed by its own merits, under
        its new name (#44)."""
        data = {"Risk Modeling": [saved_record("foo/bar", id=1, description=self.ARB_DESC)],
                "Backtesting": [saved_record("foo/bar2", id=7)]}
        table = {"foo/bar": gql_node(1, "foo/bar2", description=self.ARB_DESC),
                 "foo/bar2": gql_node(1, "foo/bar2", description=self.ARB_DESC)}
        by_id = FakeRestById({7: rest_repo(7, "foo/bar3")})
        with mock.patch.object(ur.requests, "get", by_id), contextlib.redirect_stderr(io.StringIO()):
            final, _ = self.run_collect(data, {"foo/bar": {"category": "Risk Modeling", "id": 1}}, [],
                                        self.TOKEN_HEADERS, table)
        listed = sorted((cat, r["full_name"], r["id"]) for cat, repos in final.items() for r in repos)
        self.assertEqual(listed, [("Backtesting", "foo/bar3", 7), ("Risk Modeling", "foo/bar2", 1)])
        self.assertEqual(by_id.ids, [7])

    def test_a_renamed_seed_list_read_by_its_old_name_keeps_its_place_in_a_full_section(self):
        """A seed list is read by its name in data/seed_sources.txt. When the refresh can't follow the list's rename,
        the seed pass's lookup of that name does, and the list keeps its place in a full Source Lists under its new
        name, by its curated id (#44)."""
        list_desc = "A curated list of quant trading resources"
        lists = [f"big/awesome-quant{i}" for i in range(ur.LONGER_CATEGORIES["Source Lists"])]
        table = {name: gql_node(200 + i, name, stars=5000 + i, description=list_desc) for i, name in enumerate(lists)}
        table[self.SEED] = "ERROR"
        moved = {"full_name": "seed/awesome-quant-v2", "html_url": "https://github.com/seed/awesome-quant-v2", "id": 3,
                 "description": list_desc, "stargazers_count": 40, "pushed_at": RECENT_PUSH}
        data = {"Source Lists": [saved_record(name, id=200 + i, description=list_desc) for i, name in enumerate(lists)]
                + [saved_record(self.SEED, id=3, description=list_desc, stars=40, stargazers_count=40)]}
        keys = {"GITHUB_TOKEN": "test-token", "SERPAPI_KEY": None}
        with (
            mock.patch.object(ur, "get_api_key", keys.get),
            mock.patch.object(ur, "search_repositories", lambda query, headers: []),
            mock.patch.object(ur, "fetch_readme_text", lambda owner, repo, headers: ""),
            mock.patch.object(ur, "fetch_huggingface_search", lambda query, is_dataset=False: []),
            contextlib.redirect_stderr(io.StringIO()),
        ):
            final, _ = self.run_collect(data, {self.SEED: {"category": "Source Lists", "id": 3}},
                                        [f"https://github.com/{self.SEED}"], self.TOKEN_HEADERS, table,
                                        rest={self.SEED: moved}, skip_search=False)
        # The section keeps the seed list, last by score, and drops its weakest other list.
        self.assertEqual([r["full_name"] for r in final["Source Lists"]],
                         list(reversed(lists[1:])) + ["seed/awesome-quant-v2"])

    def test_a_curated_repo_a_seed_list_links_by_an_old_name_isnt_looked_up_again(self):
        """A seed list's link to an old name of a curated repo finds the repo under its new name, and curates that name
        by the repo's curated id. The curated pass doesn't look the repo up again under that name (#44)."""
        seed_meta = {"full_name": self.SEED, "html_url": f"https://github.com/{self.SEED}", "id": 3,
                     "description": "A curated list of quant trading resources", "stargazers_count": 900}
        moved = gql_node(1, "new-owner/arbkit", stars=15, description=self.ARB_DESC)
        self.assertTrue(ur.is_bad_repo(gm.graphql_repo_to_record(moved), {}))
        table = {"old-owner/arbkit": "ERROR", "older-owner/arbkit": moved, "owner/engine": gql_node(5, "owner/engine")}
        keys = {"GITHUB_TOKEN": "test-token", "SERPAPI_KEY": None}
        with (
            mock.patch.object(ur, "get_api_key", keys.get),
            mock.patch.object(ur, "search_repositories", lambda query, headers: []),
            mock.patch.object(ur, "fetch_readme_text",
                              lambda owner, repo, headers: "- [Arbkit](https://github.com/older-owner/arbkit)"),
            mock.patch.object(ur, "fetch_huggingface_search", lambda query, is_dataset=False: []),
            contextlib.redirect_stderr(io.StringIO()),
        ):
            # run_collect's REST lookup by name fails the test for any name not in `rest`.
            final, _ = self.run_collect({"Backtesting": [saved_record("owner/engine", id=5)]},
                                        {"old-owner/arbkit": {"category": "Risk Modeling", "id": 1}},
                                        [f"https://github.com/{self.SEED}"], self.TOKEN_HEADERS, table,
                                        rest={self.SEED: seed_meta, "old-owner/arbkit": None}, skip_search=False)
        listed = sorted((cat, r["full_name"]) for cat, repos in final.items() for r in repos)
        self.assertEqual(listed, [("Backtesting", "owner/engine"), ("Risk Modeling", "new-owner/arbkit"),
                                  ("Source Lists", self.SEED)])

    def test_a_curated_repo_whose_entrys_name_is_dead_is_found_again_after_a_run_that_couldnt_list_it(self):
        """GitHub can have no repo under an entry's name any more. A run that finds another repo under the curated
        repo's saved name, and whose lookups by its id all fail, can't list the repo, so it isn't saved. The next run
        finds it by its curated id and lists it in its section under its new name, and so does the run after, which has
        its record and doesn't look the id up. Each warns that the entry has an old name (#44)."""
        curated = {"a/old": {"category": "Risk Modeling", "id": 1}}
        mine = rest_repo(1, "a/newest", description=self.ARB_DESC)
        taker = gql_node(5, "a/new", stars=500)
        # Repo 1, saved as a/new, is a/newest now, and repo 5 took a/new.
        saved = {"Risk Modeling": [saved_record("a/new", id=1, description=self.ARB_DESC)],
                 "Backtesting": [saved_record("a/mid", id=5, stars=500, stargazers_count=500)]}
        table = {"a/old": None, "a/new": taker, "a/mid": taker,
                 "a/newest": gql_node(1, "a/newest", description=self.ARB_DESC)}
        found = [("Backtesting", "a/new", 5), ("Risk Modeling", "a/newest", 1)]
        for day, answer, ids, listed in ((1, 500, [1, 1, 1], found[:1]), (2, mine, [1], found), (3, mine, [], found)):
            by_id = FakeRestById({1: answer})
            with self.subTest(day=day):
                with mock.patch.object(ur.requests, "get", by_id), contextlib.redirect_stderr(io.StringIO()) as log:
                    final, _ = self.run_collect(saved, curated, [], self.TOKEN_HEADERS, table, rest={"a/old": None})
                    ur.save_data(final)
                saved = json.loads(ur.DATA_PATH.read_text(encoding="utf-8"))
                self.assertEqual(sorted((cat, r["full_name"], r["id"]) for cat, repos in final.items() for r in repos),
                                 listed)
                self.assertEqual(by_id.ids, ids)
                self.assertEqual("::warning::GitHub has no repo under the curated name a/old any more, so the entry "
                                 "follows its curated id to repo 1, now named a/newest." in log.getvalue(), day > 1)
                missing = missing_cornerstones(["a/old"], ur.generate_readme(final), {"a/old": 1},
                                               ur.load_saved_records(ur.DATA_PATH))
                self.assertEqual(missing, [] if day > 1 else ["a/old"])

    def test_the_curated_pass_looks_a_curated_id_up_once_for_all_its_names(self):
        """Two curated names can have one id. When other repos have both, the curated pass looks the id up once, also
        when no record of the curated repo is saved: a lookup that failed isn't made again for the second name (#44)."""
        others = {"a/old": rest_repo(5, "a/old"), "b/old": rest_repo(6, "b/old")}
        by_id = FakeRestById({1: 500})
        with mock.patch.object(ur.requests, "get", by_id), contextlib.redirect_stderr(io.StringIO()) as log:
            final, _ = self.run_collect(
                {"Backtesting": [saved_record("owner/engine", id=7)]},
                {name: {"category": "Risk Modeling", "id": 1} for name in others}, [], self.TOKEN_HEADERS,
                {"a/old": "ERROR", "b/old": "ERROR", "owner/engine": gql_node(7, "owner/engine")}, rest=others)
        self.assertEqual([(cat, r["full_name"]) for cat, repos in final.items() for r in repos],
                         [("Backtesting", "owner/engine")])
        self.assertEqual(by_id.ids, [1])
        self.assertEqual(log.getvalue().count("and the lookup of the curated repo by its id, 1, failed"), 1)
        self.assertEqual(log.getvalue().count("now belongs to another repo, which isn't listed in its place"), 1)

    def test_an_answer_without_a_description_keeps_the_one_saved_for_its_repo(self):
        """GitHub can have no description for a repo whose saved one is hand-written. The refresh keeps the saved one,
        and so does any other answer of the run that's listed in place of the repo's saved record: of the seed pass, for
        a seed list or a repo it links by its name or an old one, of a search, or of the curated pass. A description
        GitHub has replaces it (#44)."""
        curated = {"a/old": {"category": "Risk Modeling", "id": 1}}
        list_desc = "A curated list of quant trading resources"
        for (desc_case, github_desc), (case, saved_name, answers, rest, search, link) in itertools.product(
            (("GitHub has none", None), ("GitHub has one", "Pairs trading library, by GitHub")),
            (("a seed list links the repo by its name", "a/new", {"a/new": "found"}, False, False, "a/new"),
             ("a seed list links the repo by an old name", "a/new", {"a/older": "found"}, False, False, "a/older"),
             ("a search finds the repo under its new name", "a/old", {}, False, True, "x/none"),
             ("the curated pass looks the entry's name up", "a/new", {}, True, False, "x/none")),
        ):
            node = gql_node(1, "a/new", description=github_desc)
            table = {"a/old": "ERROR", "a/new": "ERROR", "x/none": None, self.SEED: "ERROR",
                     "owner/engine": gql_node(5, "owner/engine"),
                     **{name: ("ERROR", node) if name == saved_name else node for name in answers}}
            mine = rest_repo(1, "a/new", description=github_desc)
            seed_meta = rest_repo(3, self.SEED, stars=900, description=None)
            with self.subTest(desc_case, found_by=case):
                self.collect_with_discovery(
                    {"Risk Modeling": [saved_record(saved_name, id=1, description=self.ARB_DESC)],
                     "Source Lists": [saved_record(self.SEED, id=3, description=list_desc)],
                     "Backtesting": [saved_record("owner/engine", id=5)]},
                    curated, table, {"a/old": mine if rest else None, self.SEED: seed_meta},
                    search=[mine] if search else (), seeds=[self.SEED], readme=f"- [X](https://github.com/{link})",
                    save=True)
                saved = ur.load_saved_records(ur.DATA_PATH)
                self.assertEqual([(r["full_name"], r["description"], r["forks"]) for r in saved if r["id"] in (1, 3)],
                                 [("a/new", github_desc or self.ARB_DESC, 10), (self.SEED, list_desc, 10)])

    def test_no_pass_lists_another_repo_under_a_curated_name_when_the_curated_repo_is_gone(self):
        """When no repo has the curated id any more and another repo has the curated name, nothing lists that repo in
        the curated repo's place: not search, not a seed list's link to the name, and not the curated pass, which
        looks the curated repo up by its id once more and warns that the entry needs updating or removing (#44)."""
        other_rest = rest_repo(2, "foo/bar", stars=5000, description=self.ARB_DESC)
        seed_meta = {"full_name": self.SEED, "html_url": f"https://github.com/{self.SEED}", "id": 3,
                     "description": "A curated list of quant trading resources", "stargazers_count": 900}
        seed_readme = "- [Bar](https://github.com/foo/bar): links the curated repo by its old name"
        by_id = FakeRestById({1: 404})
        keys = {"GITHUB_TOKEN": "test-token", "SERPAPI_KEY": None}
        with (
            mock.patch.object(ur, "get_api_key", keys.get),
            mock.patch.object(ur, "search_repositories", lambda query, headers: [dict(other_rest)]),
            mock.patch.object(ur, "fetch_readme_text", lambda owner, repo, headers: seed_readme),
            mock.patch.object(ur, "fetch_huggingface_search", lambda query, is_dataset=False: []),
            mock.patch.object(ur.requests, "get", by_id),
            contextlib.redirect_stderr(io.StringIO()) as log,
        ):
            final, fake = self.run_collect(
                {"Risk Modeling": [saved_record("foo/bar", id=1, description=self.ARB_DESC)]},
                curated={"foo/bar": {"category": "Risk Modeling", "id": 1}},
                seeds=[f"https://github.com/{self.SEED}"],
                headers=self.TOKEN_HEADERS,
                table={"foo/bar": gql_node(2, "foo/bar", stars=5000, description=self.ARB_DESC)},
                rest={self.SEED: seed_meta, "foo/bar": other_rest},
                skip_search=False,
            )
        listed = [(cat, r["full_name"]) for cat, repos in final.items() for r in repos]
        self.assertEqual(listed, [("Source Lists", self.SEED)])
        self.assertEqual(by_id.ids, [1, 1])  # the refresh's and the curated pass's
        self.assertIn(["foo/bar"], fake.queries, "the seed list's link should have been looked up")
        self.assertIn("::warning::Curated name foo/bar now belongs to repo id 2, and GitHub has no repo with the "
                      "curated id 1 any more", log.getvalue())

    def test_a_record_under_a_curated_name_that_isnt_the_curated_repo_is_left_out(self):
        """A record saved under a curated name with another repo's id isn't listed on a run whose refresh can't look the
        curated repo up by id: not from the saved data, and not by the curated pass. That pass looks the curated repo
        up by its id once more, though no record of it is saved, and lists it in its section under its new name. If
        that lookup fails too, it warns (#44)."""
        data = {
            "Risk Modeling": [saved_record("foo/bar", id=2, description=self.ARB_DESC)],
            "Backtesting": [saved_record("owner/engine", id=5)],
        }
        table = {"foo/bar": gql_node(2, "foo/bar", description=self.ARB_DESC),
                 "owner/engine": gql_node(5, "owner/engine")}
        for case, answer, found, outcome in (
            ("fails", 500, [], "and the lookup of the curated repo by its id, 1, failed, so it isn't listed."),
            ("finds it", (500, rest_repo(1, "foo/bar-legacy", description=self.ARB_DESC)),
             [("Risk Modeling", "foo/bar-legacy", 1)], "not its curated id 1, so the entry for foo/bar follows repo 1, "
             "now named foo/bar-legacy."),
        ):
            by_id = FakeRestById({1: answer})
            with self.subTest(second_lookup_by_id=case):
                with mock.patch.object(ur.requests, "get", by_id), contextlib.redirect_stderr(io.StringIO()) as log:
                    final, _ = self.run_collect(json.loads(json.dumps(data)),
                                                {"foo/bar": {"category": "Risk Modeling", "id": 1}}, [],
                                                self.TOKEN_HEADERS, table,
                                                rest={"foo/bar": gm.graphql_repo_to_record(table["foo/bar"])})
                self.assertEqual(sorted((cat, r["full_name"], r["id"]) for cat, repos in final.items() for r in repos),
                                 [("Backtesting", "owner/engine", 5)] + found)
                self.assertEqual(by_id.ids, [1, 1])
                self.assertIn("lookup by id failed for foo/bar (id 1)", log.getvalue())
                self.assertEqual([line.split(outcome)[0] for line in log.getvalue().splitlines()
                                  if line.startswith("::warning::Curated name")],
                                 ["::warning::Curated name foo/bar now belongs to repo id 2, "])

    def test_the_seed_pass_skips_a_curated_seed_list_whose_name_another_repo_took(self):
        """A seed list curated with its id, renamed after another repo took its name, stays in Source Lists under its
        new name. The seed pass doesn't list the repo now under the name, or read its README, and warns (#44)."""
        list_desc = "A curated list of quant trading resources"
        other = gql_node(2, self.SEED, description="Another repo, created under the old name")
        by_id = FakeRestById({1: rest_repo(1, "seed/awesome-quant-legacy", description=list_desc)})
        readmes = []

        def fetch_readme_text(owner, repo, headers):
            readmes.append(f"{owner}/{repo}")
            return ""

        keys = {"GITHUB_TOKEN": "test-token", "SERPAPI_KEY": None}
        with (
            mock.patch.object(ur, "get_api_key", keys.get),
            mock.patch.object(ur, "search_repositories", lambda query, headers: []),
            mock.patch.object(ur, "fetch_readme_text", fetch_readme_text),
            mock.patch.object(ur, "fetch_huggingface_search", lambda query, is_dataset=False: []),
            mock.patch.object(ur.requests, "get", by_id),
            contextlib.redirect_stderr(io.StringIO()) as log,
        ):
            final, _ = self.run_collect(
                {"Source Lists": [saved_record(self.SEED, id=1, description=list_desc)]},
                curated={self.SEED: {"category": "Source Lists", "id": 1}},
                seeds=[f"https://github.com/{self.SEED}"],
                headers=self.TOKEN_HEADERS,
                table={self.SEED: other},
                rest={self.SEED: gm.graphql_repo_to_record(other)},
                skip_search=False,
            )
        listed = [(cat, r["full_name"], r["id"]) for cat, repos in final.items() for r in repos]
        self.assertEqual(listed, [("Source Lists", "seed/awesome-quant-legacy", 1)])
        self.assertEqual(readmes, [])
        self.assertIn(f"::warning::Seed list {self.SEED} now belongs to another repo", log.getvalue())

    def test_a_curated_repos_stale_record_gives_way_to_the_repo_now_under_its_name(self):
        """A curated repo's record, saved under a name the repo has since left, is kept as saved when the refresh can't
        look it up. Its id curates the name only until an answer of the run shows another repo under it: a search
        result, a seed list's link, or the curated pass's lookup. Then the record isn't listed, the repo that has the
        name is, by its own merits, and no warning blames the curated entry for it. The curated repo is held back, as
        when the refresh finds another repo under its record's name: if nothing has listed it by the end of the curated
        pass, it's looked up by its id and listed in its section under its new name, so a renamed cornerstone isn't
        missing from the README. With no repo under the id, or if the lookup fails, it isn't listed, and the run warns.
        If the lookup fails and no listed repo has the saved record's name, as when the repo that took the name has
        renamed itself since, the saved record is listed after all (#44)."""
        seed_meta = {"full_name": self.SEED, "html_url": f"https://github.com/{self.SEED}", "id": 3,
                     "description": "A curated list of quant trading resources", "stargazers_count": 900}
        holder = rest_repo(7, "a/mid", stars=500)
        # The refresh's lookup of the stale record's name fails, and a later one finds the repo that has it now.
        table = {"a/old": "ERROR", "a/mid": ("ERROR", gql_node(7, "a/mid", stars=500)),
                 "owner/engine": gql_node(8, "owner/engine")}
        moved = rest_repo(1, "a/new", stars=300, description=self.ARB_DESC)
        for (case, stars, search, seeds, rest, found), (lookup, answer, curated_repo, warning) in itertools.product(
            (("a search finds the repo", 5, [holder], [], {}, [("Backtesting", "a/mid", 7)]),
             ("a seed list links it", 5, [], [self.SEED], {self.SEED: seed_meta},
              [("Backtesting", "a/mid", 7), ("Source Lists", self.SEED, 3)]),
             # A record without stars doesn't keep the curated pass from looking its name up.
             ("the curated pass looks it up", 0, [], [], {"a/mid": holder}, [("Backtesting", "a/mid", 7)]),
             # The repo that took the name has renamed itself since, so its answer comes back under another name.
             ("the curated pass's lookup redirects to it", 0, [], [], {"a/mid": rest_repo(7, "a/seven", stars=500)},
              [("Backtesting", "a/seven", 7)])),
            (("finds it", moved, [("Risk Modeling", "a/new", 1)], None),
             ("answers 404", 404, [], "and GitHub has no repo with the curated id 1 any more"),
             ("fails", 500, [], "and the lookup of the curated repo by its id, 1, failed, so it isn't listed")),
        ):
            with self.subTest(case, lookup_by_id=lookup):
                data = {"Backtesting": [saved_record("owner/engine", id=8)],
                        "Risk Modeling": [saved_record("a/mid", id=1, stars=stars, stargazers_count=stars,
                                                       description=self.ARB_DESC)]}
                listed, _, log = self.collect_with_discovery(
                    data, {"a/old": {"category": "Risk Modeling", "id": 1}}, table, {"a/old": None, **rest},
                    search=search, seeds=seeds, readme="- [Mid](https://github.com/a/mid)", by_id={1: answer})
                if answer == 500 and ("Backtesting", "a/mid", 7) not in found:
                    curated_repo, warning = [("Risk Modeling", "a/mid", 1)], warning.replace(
                        "it isn't listed", "its saved record is listed, with a link that opens another repo")
                self.assertEqual(listed, sorted(found + curated_repo + [("Backtesting", "owner/engine", 8)]))
                self.assertIn("stale record: a/mid is repo id 7 now, not 1", log)
                self.assertNotIn("::warning::Curated name", log)
                warnings = [line for line in log.splitlines() if line.startswith("::warning::a/mid")]
                self.assertEqual(len(warnings), 0 if warning is None else 1)
                if warning:
                    self.assertIn("::warning::a/mid, the name the curated repo for a/old was saved under, now belongs "
                                  f"to another repo, {warning}", log)

    def test_a_stale_record_under_its_entrys_own_name_gives_way_once_the_run_finds_another_repo_there(self):
        """A curated repo's record under its entry's own name is stale when the refresh can't look it up and another
        repo has taken the name. It isn't listed once an answer of the run shows that: a search result, a seed list's
        link, or the seed list itself, also when the answer comes back under another name, as the repo that took the
        name can have renamed itself. The curated repo is looked up by its id instead, and listed in its section under
        its new name. The other repo isn't listed under the entry's name. If no repo has the id, the run warns; if that
        lookup fails, the saved record is listed after all, with a warning, so a cornerstone isn't missing. An answer
        that shows the curated repo itself changes nothing (#44)."""
        list_desc = "A curated list of quant trading resources"
        other = rest_repo(2, "foo/bar", stars=900)
        taker = rest_repo(2, "x/taker", stars=900)
        links = "- [Bar](https://github.com/Foo/Bar)"
        self_meta = rest_repo(3, self.SEED, description=list_desc)
        seeds = {self.SEED: self_meta}
        bar = {"foo/bar": {"category": "Risk Modeling", "id": 1}}
        the_seed = {self.SEED: {"category": "Source Lists", "id": 1}}
        seed_row, taker_row = ("Source Lists", self.SEED, 3), ("Backtesting", "x/taker", 2)
        for (case, curated, second, search, rest, readme, found), (lookup, by_id) in itertools.product(
            (("a search finds the other repo", bar, None, [other], {"foo/bar": other}, "", []),
             ("and the curated pass's lookup fails", bar, None, [other], {"foo/bar": None}, "", []),
             ("a seed list links it", bar, gql_node(2, "foo/bar", stars=900), [], {"foo/bar": other, **seeds}, links,
              [seed_row]),
             ("a seed list's link redirects to it", bar, gql_node(2, "x/taker", stars=900), [],
              {"foo/bar": taker, **seeds}, links, [seed_row, taker_row]),
             ("the entry is a seed list", the_seed, None, [], {self.SEED: rest_repo(2, self.SEED)}, "", []),
             ("a seed list's name redirects to it", the_seed, None, [], {self.SEED: taker}, "", [])),
            (("finds it", "a/new"), ("finds no repo", 404), ("fails", 500)),
        ):
            with self.subTest(case, lookup_by_id=lookup):
                (name, entry), = curated.items()
                section, desc = entry["category"], self.ARB_DESC if curated is bar else list_desc
                table = {name: ("ERROR", second or "ERROR"), "owner/engine": gql_node(8, "owner/engine")}
                data = {section: [saved_record(name, id=1, description=desc)],
                        "Backtesting": [saved_record("owner/engine", id=8)]}
                answer = rest_repo(1, by_id, description=desc) if by_id == "a/new" else by_id
                listed, _, log = self.collect_with_discovery(
                    data, curated, table, rest, search=search, readme=readme, by_id={1: answer},
                    seeds=[self.SEED] if self.SEED in rest else [])
                mine = {"a/new": [(section, "a/new", 1)], 404: [], 500: [(section, name, 1)]}[by_id]
                self.assertEqual(listed, sorted(found + mine + [("Backtesting", "owner/engine", 8)]))
                self.assertIn(f"stale record: {name} is repo id 2 now, not 1", log)
                self.assertIn(f"::warning::Curated name {name} now belongs to ", log)
        mine = rest_repo(1, "foo/bar", stars=900, description=self.ARB_DESC)
        listed, _, log = self.collect_with_discovery(
            {"Risk Modeling": [saved_record("foo/bar", id=1, description=self.ARB_DESC)],
             "Backtesting": [saved_record("owner/engine", id=8)]},
            bar, {"foo/bar": "ERROR", "owner/engine": gql_node(8, "owner/engine")}, {}, search=[mine])
        self.assertEqual(listed, [("Backtesting", "owner/engine", 8), ("Risk Modeling", "foo/bar", 1)])
        self.assertNotIn("stale record", log)

    def test_a_saved_record_that_isnt_an_entrys_repo_doesnt_hold_its_name(self):
        """A record under an entry's name that the refresh couldn't look up holds the name only for the repo with the
        entry's id. Another repo's record under it isn't listed, and the curated repo a search finds there is. An entry
        without an id can't tell which repo is its own, so its record keeps its place, as any curated one does
        (#44)."""
        for case, entry, listed_id in (("another repo's record", {"category": "Risk Modeling", "id": 1}, 1),
                                       ("an entry without an id", {"category": "Risk Modeling"}, 9)):
            with self.subTest(case):
                listed, _, log = self.collect_with_discovery(
                    {"Risk Modeling": [saved_record("foo/bar", id=9, description=self.ARB_DESC)],
                     "Backtesting": [saved_record("owner/engine", id=8)]},
                    {"foo/bar": entry}, {"foo/bar": "ERROR", "owner/engine": gql_node(8, "owner/engine")},
                    {"foo/bar": None}, search=[rest_repo(1, "foo/bar", stars=900, description=self.ARB_DESC)])
                self.assertEqual(listed, [("Backtesting", "owner/engine", 8), ("Risk Modeling", "foo/bar", listed_id)])
                self.assertNotIn("stale record", log)

    def test_a_curated_repo_saved_under_two_names_loses_only_the_stale_one(self):
        """A curated repo can be saved under its entry's name and under another. When neither can be looked up and a
        search finds another repo under one, only that record goes: the repo stays listed under the other name, and
        isn't looked up by its id (#44)."""
        for taken, left in (("a/mid", "foo/bar"), ("foo/bar", "a/mid")):
            with self.subTest(taken=taken):
                holder = rest_repo(7, taken, stars=900)
                listed, _, log = self.collect_with_discovery(
                    {"Risk Modeling": [saved_record(name, id=1, description=self.ARB_DESC) for name in (left, taken)],
                     "Backtesting": [saved_record("owner/engine", id=8)]},
                    {"foo/bar": {"category": "Risk Modeling", "id": 1}},
                    {"foo/bar": "ERROR", "a/mid": "ERROR", "owner/engine": gql_node(8, "owner/engine")},
                    {taken: holder}, search=[holder])
                self.assertIn(f"stale record: {taken} is repo id 7 now, not 1", log)
                self.assertEqual(listed, sorted(
                    [("Backtesting", "owner/engine", 8), ("Risk Modeling", left, 1)]
                    + ([("Backtesting", "a/mid", 7)] if taken == "a/mid" else [])))

    def test_a_held_back_record_under_another_entrys_name_isnt_listed_when_its_repo_cant_be_found(self):
        """A curated repo's saved record can have the name of another entry, whose repo the run doesn't find. When the
        lookup of the first repo by its id fails too, its record isn't listed under the other entry's name, and the
        warning says so (#44)."""
        curated = {"x/old": {"category": "Risk Modeling", "id": 1}, "y/old": {"category": "Backtesting", "id": 2}}
        listed, _, log = self.collect_with_discovery(
            {"Backtesting": [saved_record("x/old", id=2), saved_record("owner/engine", id=8)]}, curated,
            {"x/old": "ERROR", "y/old": "ERROR", "owner/engine": gql_node(8, "owner/engine")},
            {"x/old": None, "y/old": None}, by_id={2: 500})
        self.assertEqual(listed, [("Backtesting", "owner/engine", 8)])
        self.assertIn("the lookup of the curated repo by its id, 2, failed, so it isn't listed.", log)

    def test_a_repo_that_took_a_name_a_followed_repo_left_is_listed(self):
        """When the refresh follows a saved repo by its id away from a name another repo has taken, the name is that
        repo's: a search result, or a seed list's link, lists it, in its entry's section if its id is curated. The seed
        list's link counts for it, not for the repo that left (#44)."""
        curated = {"a/old": {"category": "Risk Modeling", "id": 1}}
        node = {"stars": 400, "description": self.ARB_DESC}
        followed = {9: rest_repo(9, "a/new-legacy", stars=300)}
        seed_meta = rest_repo(3, self.SEED, description="A curated list of quant trading resources")
        for (who, entries, section), (how, search, seeds) in itertools.product(
            (("a curated repo", curated, "Risk Modeling"), ("an uncurated repo", {}, "Statistical Arbitrage")),
            (("a search finds it", [rest_repo(1, "a/new", **node)], []), ("a seed list links it", [], [self.SEED])),
        ):
            with self.subTest(who, how=how):
                listed, _, _ = self.collect_with_discovery(
                    {"Backtesting": [saved_record("a/new", id=9), saved_record("owner/engine", id=8)]}, entries,
                    {"a/old": "ERROR", "a/new": gql_node(1, "a/new", **node),
                     "owner/engine": gql_node(8, "owner/engine")},
                    {"a/old": None, self.SEED: seed_meta}, search=search, seeds=seeds,
                    readme="- [New](https://github.com/a/new)", by_id=followed, save=True)
                self.assertEqual(listed, sorted(
                    [("Backtesting", "a/new-legacy", 9), ("Backtesting", "owner/engine", 8), (section, "a/new", 1)]
                    + ([("Source Lists", self.SEED, 3)] if seeds else [])))
                credited = [r["full_name"] for r in ur.load_saved_records(ur.DATA_PATH) if r.get("seed_sources")]
                self.assertEqual(credited, ["a/new"] if seeds else [])

    def test_a_stale_records_url_in_another_case_is_the_refreshed_records(self):
        """GitHub's names are case-insensitive, so a stale record's URL can spell the name another way than GitHub does
        for the repo that has it now. Both open one page, so only the refreshed record is listed, whichever comes first
        in the saved data, or a seed list's link finds, and another repo's stale record is kept for the next run's
        lookup, as when the case is the same (#44)."""
        holder = saved_record("a/n3", id=7, stars=400, stargazers_count=400)
        engine = {"owner/engine": gql_node(5, "owner/engine")}
        now = gql_node(7, "a/N2", stars=400)
        for case, repo_id, kept in (("another repo's", 9, [("Candidates to Review", "a/n2", 9)]),
                                    ("the same repo's", 7, [])):
            stale = saved_record("a/n2", id=repo_id, stars=30, stargazers_count=30)
            for order, records in (("last", [holder, stale]), ("first", [stale, holder])):
                with self.subTest(case, stale_record=order), contextlib.redirect_stderr(io.StringIO()), \
                        mock.patch.object(ur.requests, "get", FakeRestById({})):
                    final, _ = self.run_collect({"Backtesting": records + [saved_record("owner/engine", id=5)]}, {}, [],
                                                self.TOKEN_HEADERS, {"a/n3": now, "a/n2": "ERROR", **engine})
                    self.assertEqual(
                        sorted((cat, r["full_name"], r["id"]) for cat, repos in final.items() for r in repos),
                        [("Backtesting", "a/N2", 7), ("Backtesting", "owner/engine", 5)] + kept)

    def test_a_curated_repos_record_under_a_name_the_run_curates_for_another_curated_repo_is_looked_up_by_its_id(self):
        """A curated repo's record the refresh couldn't update can be under a name the run curates for another curated
        repo, here the new name the refresh found that repo under. The record isn't listed, as its link opens the other
        repo. It's held back, so if nothing lists the repo, the run looks it up by its id and lists it in its section
        under its new name, and both cornerstones stay in the README (#44)."""
        curated = {"x/old": {"category": "Risk Modeling", "id": 1}, "y/old": {"category": "Backtesting", "id": 2}}
        data = {"Backtesting": [saved_record("x/new", id=2, stars=200, stargazers_count=200),
                                saved_record("owner/engine", id=5)]}
        table = {"x/old": gql_node(1, "x/new", stars=300, description=self.ARB_DESC), "x/new": "ERROR",
                 "y/old": "ERROR", "owner/engine": gql_node(5, "owner/engine")}
        mine = rest_repo(1, "x/new", stars=300, description=self.ARB_DESC)
        for case, answer in (("fails", None), ("finds another repo", rest_repo(8, "y/old", description="A to-do app"))):
            by_id = FakeRestById({2: rest_repo(2, "y/new", stars=200)})
            with self.subTest(curated_pass_lookup_of_y_old=case):
                with mock.patch.object(ur.requests, "get", by_id), contextlib.redirect_stderr(io.StringIO()):
                    final, _ = self.run_collect(data, curated, [], self.TOKEN_HEADERS, table,
                                                rest={"x/new": mine, "y/old": answer})
                    ur.save_data(final)
                self.assertEqual(sorted((cat, r["full_name"], r["id"]) for cat, repos in final.items() for r in repos),
                                 [("Backtesting", "owner/engine", 5), ("Backtesting", "y/new", 2),
                                  ("Risk Modeling", "x/new", 1)])
                self.assertEqual(by_id.ids, [2])
                self.assertEqual(missing_cornerstones(["x/old", "y/old"], ur.generate_readme(final),
                                                      {"x/old": 1, "y/old": 2}, ur.load_saved_records(ur.DATA_PATH)),
                                 [])

    def test_a_curated_repo_the_refresh_finds_is_listed_when_no_record_of_it_is_saved(self):
        """A curated repo the refresh finds is listed in its section from that answer, though no record of it is saved
        and the run's lookups of its names fail: under its curated name, or by its curated id under its new name, when
        it was renamed after another repo took its name. Another repo's stale record under the curated name gets its
        own repo's answer, so neither takes the other's place (#44)."""
        curated = {"c/old": {"category": "Execution and HFT", "id": 2}}
        engine = {"owner/engine": gql_node(5, "owner/engine")}
        mine = rest_repo(2, "c/new", stars=15, description=self.ARB_DESC)
        other = {9: rest_repo(9, "x/moved", stars=400)}
        for (how, table, by_id, name, line), (case, saved, others, listed) in itertools.product(
            (("by its curated id", dict(engine, **{"c/old": gql_node(7, "c/old", description="A to-do list app")}),
              {2: mine}, "c/new", "so the entry follows repo 2, now named c/new"),
             ("under its curated name",
              dict(engine, **{"c/old": gql_node(2, "c/old", stars=15, description=self.ARB_DESC)}), {}, "c/old", "")),
            (("nothing is saved under the name", [], {}, []),
             ("another repo's stale record is", [saved_record("c/old", id=9, stars=400, stargazers_count=400)], other,
              [("Backtesting", "x/moved", 9)])),
        ):
            by_id = FakeRestById({**by_id, **others})
            with self.subTest(how, saved=case):
                with mock.patch.object(ur.requests, "get", by_id), contextlib.redirect_stderr(io.StringIO()) as log:
                    final, _ = self.run_collect({"Backtesting": [saved_record("owner/engine", id=5)] + saved}, curated,
                                                [], self.TOKEN_HEADERS, table, rest={"c/old": None, "c/new": None})
                    ur.save_data(final)
                self.assertEqual(sorted((cat, r["full_name"], r["id"]) for cat, repos in final.items() for r in repos),
                                 sorted(listed + [("Backtesting", "owner/engine", 5), ("Execution and HFT", name, 2)]))
                self.assertEqual(sorted(by_id.ids), sorted(by_id.answers))
                self.assertIn(line, log.getvalue())
                self.assertEqual(missing_cornerstones(["c/old"], ur.generate_readme(final), {"c/old": 2},
                                                      ur.load_saved_records(ur.DATA_PATH)), [])

    def test_a_curated_repo_found_under_another_entrys_name_isnt_listed_and_the_run_warns(self):
        """GitHub can show a curated repo under a name curated for another repo: here repo 1 took b/old after repo 2,
        curated as b/old, left it for b/new. Repo 1 isn't listed under that name, as the README would pin it in the
        other entry's place: the run warns, once, that the entries need updating, whether the refresh finds it there,
        its lookup by id does, once the refresh couldn't look its record up, or the curated pass's lookup of its
        curated name does. An answer of the refresh isn't looked up again by id. The other curated repo is listed under
        its new name, whether the refresh finds it by its id or, with no record of it saved, the curated pass does
        (#44)."""
        curated = {"a/old": {"category": "Risk Modeling", "id": 1}, "b/old": {"category": "Backtesting", "id": 2}}
        mine = gql_node(1, "b/old", description=self.ARB_DESC)
        engine = [("Backtesting", "owner/engine", 5)]
        for case, table, saved_name, answers, rest, listed, copies in (
            ("the refresh finds it", {"a/old": mine, "b/old": mine}, "a/old", {2: rest_repo(2, "b/new")},
             {"b/new": None}, engine + [("Backtesting", "b/new", 2)], []),
            ("the refresh finds it, and a copy of its record is saved in Candidates to Review",
             {"a/old": mine, "b/old": mine}, "a/old", {2: rest_repo(2, "b/new")}, {"b/new": None},
             engine + [("Backtesting", "b/new", 2)], [saved_record("a/old", id=1, description=self.ARB_DESC)]),
            ("its lookup by id finds it", {"a/old": "ERROR", "b/old": "ERROR"}, "b/old",
             {1: rest_repo(1, "b/old", description=self.ARB_DESC), 2: rest_repo(2, "b/new")},
             {"a/old": None, "b/old": rest_repo(1, "b/old", description=self.ARB_DESC)},
             engine + [("Backtesting", "b/new", 2)], []),
            ("the curated pass finds it, with no record of it saved", {"a/old": "ERROR", "b/old": "ERROR"}, None,
             {2: rest_repo(2, "b/new")}, {"a/old": rest_repo(1, "b/old", description=self.ARB_DESC),
                                          "b/old": rest_repo(1, "b/old", description=self.ARB_DESC)},
             engine + [("Backtesting", "b/new", 2)], []),
        ):
            data = {"Backtesting": [saved_record("owner/engine", id=5)]}
            if saved_name:
                data["Risk Modeling"] = [saved_record(saved_name, id=1, description=self.ARB_DESC)]
            by_id = FakeRestById(answers)
            with self.subTest(case):
                with mock.patch.object(ur.requests, "get", by_id), contextlib.redirect_stderr(io.StringIO()) as log:
                    final, _ = self.run_collect(data, curated, [], self.TOKEN_HEADERS,
                                                dict(table, **{"owner/engine": gql_node(5, "owner/engine")}), rest=rest,
                                                candidates=copies)
                self.assertEqual(sorted((cat, r["full_name"], r["id"]) for cat, repos in final.items() for r in repos),
                                 sorted(listed))
                self.assertEqual(sorted(by_id.ids), sorted(answers))
                warnings = [line for line in log.getvalue().splitlines() if line.startswith("::warning::")]
                self.assertEqual([line for line in warnings if "repo 1," in line], [
                    "::warning::The curated repo for a/old, repo 1, is now named b/old, a name curated for another "
                    "repo, so it isn't listed. Update the entries in data/curated_mappings.json."])

    def test_the_warning_for_a_curated_repo_under_another_entrys_name_names_its_listed_record(self):
        """The curated pass can find a curated repo under a name curated for another repo while the repo's saved record,
        which the refresh couldn't update, is listed in its section under another name: the warning names that
        record, rather than say the curated repo isn't listed (#44)."""
        curated = {"a/old": {"category": "Risk Modeling", "id": 1}, "b/old": {"category": "Backtesting", "id": 2}}
        data = {"Backtesting": [saved_record("owner/engine", id=5)],
                "Risk Modeling": [saved_record("c/mid", id=1, description=self.ARB_DESC)]}
        rest = {"a/old": rest_repo(1, "b/old", description=self.ARB_DESC),
                "b/old": rest_repo(1, "b/old", description=self.ARB_DESC)}
        table = {"a/old": "ERROR", "b/old": "ERROR", "c/mid": "ERROR", "owner/engine": gql_node(5, "owner/engine")}
        by_id = FakeRestById({2: 404})  # the other curated repo is gone
        with mock.patch.object(ur.requests, "get", by_id), contextlib.redirect_stderr(io.StringIO()) as log:
            final, _ = self.run_collect(data, curated, [], self.TOKEN_HEADERS, table, rest=rest)
        self.assertEqual(sorted((cat, r["full_name"], r["id"]) for cat, repos in final.items() for r in repos),
                         [("Backtesting", "owner/engine", 5), ("Risk Modeling", "c/mid", 1)])
        self.assertEqual([line for line in log.getvalue().splitlines() if "repo 1," in line], [
            "::warning::The curated repo for a/old, repo 1, is now named b/old, a name curated for another repo, so it "
            "isn't listed under that name, only as c/mid. Update the entries in data/curated_mappings.json."])

    def test_a_curated_repos_record_keeps_its_name_when_an_answer_shows_the_repo_still_has_it(self):
        """A curated repo's record the refresh couldn't update curates its name by its id, and keeps it when an answer
        of the run finds the same repo under the name: a search result, a seed list's link, or the curated pass's
        lookup. The repo is listed once, in its section (#44)."""
        seed_meta = {"full_name": self.SEED, "html_url": f"https://github.com/{self.SEED}", "id": 3,
                     "description": "A curated list of quant trading resources", "stargazers_count": 900}
        same = rest_repo(1, "a/mid", stars=0, description=self.ARB_DESC)
        table = {"a/old": "ERROR", "a/mid": ("ERROR", gql_node(1, "a/mid", stars=0, description=self.ARB_DESC)),
                 "owner/engine": gql_node(8, "owner/engine")}
        for case, search, seeds, rest, found in (
            ("a search finds the repo", [same], [], {}, []),
            ("a seed list links it", [], [self.SEED], {self.SEED: seed_meta}, [("Source Lists", self.SEED, 3)]),
            # A record without stars doesn't keep the curated pass from looking its name up.
            ("the curated pass looks it up", [], [], {"a/mid": same}, []),
        ):
            with self.subTest(case):
                data = {"Backtesting": [saved_record("owner/engine", id=8)],
                        "Risk Modeling": [saved_record("a/mid", id=1, stars=0, stargazers_count=0,
                                                       description=self.ARB_DESC)]}
                listed, _, log = self.collect_with_discovery(
                    data, {"a/old": {"category": "Risk Modeling", "id": 1}}, table, {"a/old": None, **rest},
                    search=search, seeds=seeds, readme="- [Mid](https://github.com/a/mid)")
                self.assertEqual(listed, sorted(found + [("Backtesting", "owner/engine", 8),
                                                         ("Risk Modeling", "a/mid", 1)]))
                self.assertNotIn("stale record", log)

    def test_a_curated_repo_refreshed_under_a_name_another_curated_repos_stale_record_holds_keeps_its_section(self):
        """A curated repo can take a name another curated repo has left, and the refresh can find it under that name
        while it can't look the other repo's record up, which keeps the name. The record the refresh updated has the
        name: the stale record doesn't curate it first, whatever their order in the saved data, and isn't listed.
        Both curated repos keep their sections (#44)."""
        risk = "Value at risk and portfolio risk modeling library"
        curated = {"a/o": {"category": "Backtesting", "id": 1}, "z/p": {"category": "Risk Modeling", "id": 2}}
        table = {"a/o": gql_node(1, "a/m"), "y/q": gql_node(2, "z/n", description=risk), "z/n": "ERROR",
                 "z/p": "ERROR"}
        rest = {"z/p": rest_repo(2, "z/n", description=risk), "a/m": rest_repo(1, "a/m")}
        stale, holder = saved_record("z/n", id=1), saved_record("y/q", id=2, description=risk)
        for case, data in (("the stale record first", {"Backtesting": [stale], "Risk Modeling": [holder]}),
                           ("the stale record last", {"Risk Modeling": [holder], "Backtesting": [stale]})):
            with self.subTest(case), contextlib.redirect_stderr(io.StringIO()):
                final, _ = self.run_collect(data, curated, [], self.TOKEN_HEADERS, table, rest=rest)
                listed = sorted((cat, r["full_name"], r["id"]) for cat, repos in final.items() for r in repos)
                self.assertEqual(listed, [("Backtesting", "a/m", 1), ("Risk Modeling", "z/n", 2)])

    def test_a_seed_list_renamed_to_a_name_a_curated_repos_stale_record_holds_is_read(self):
        """A seed list can be renamed to a name a curated repo has left, when the refresh can't look up the curated
        repo's record under it. The seed pass's lookup of the list finds the list under that name: the stale record
        isn't listed, and the list is read, and listed in Source Lists under its new name (#44)."""
        list_desc = "A curated list of quant trading resources"
        list_meta = {"full_name": "z/n", "html_url": "https://github.com/z/n", "id": 3, "description": list_desc,
                     "stargazers_count": 900, "pushed_at": RECENT_PUSH}
        curated = {"c/o": {"category": "Risk Modeling", "id": 1}, "z/list": {"category": "Source Lists", "id": 3}}
        data = {"Backtesting": [saved_record("a/engine", id=5)],
                "Risk Modeling": [saved_record("z/n", id=1, description=self.ARB_DESC)]}
        table = {"a/engine": gql_node(5, "a/engine"), "c/o": gql_node(1, "c/m", description=self.ARB_DESC),
                 "z/list": "ERROR", "z/n": "ERROR",
                 "x/linked": gql_node(44, "x/linked", stars=300, description="Crypto trading bot with backtesting")}
        listed, readmes, log = self.collect_with_discovery(
            data, curated, table, {"z/list": list_meta, "c/m": rest_repo(1, "c/m", description=self.ARB_DESC)},
            seeds=["z/list"], readme="- [Linked](https://github.com/x/linked)")
        self.assertEqual(listed, [("Backtesting", "a/engine", 5), ("Backtesting", "x/linked", 44),
                                  ("Risk Modeling", "c/m", 1), ("Source Lists", "z/n", 3)])
        self.assertEqual(readmes, ["z/list"])
        self.assertNotIn("::warning::Seed list", log)

    def test_the_seed_pass_skips_a_seed_list_whose_name_leads_to_another_repo(self):
        """A seed list curated with its id can be renamed, and another repo can take its old name and then rename
        itself, so the old name leads to that repo. The seed pass doesn't list that repo in Source Lists, or read its
        README as the list's, and warns; the list stays in Source Lists under its new name. A curated repo that took
        the name keeps its own section (#44)."""
        list_desc = "A curated list of quant trading resources"
        taker = rest_repo(9, "seed/todo", stars=40, description="A todo list app for teams")
        node = gql_node(9, "seed/todo", stars=40, description=taker["description"])
        by_id = {1: rest_repo(1, "seed/awesome-quant-v2", description=list_desc)}
        data = {"Source Lists": [saved_record(self.SEED, id=1, description=list_desc)]}
        for case, curated, expected in (
            ("an uncurated repo took the name", {}, []),
            ("a curated repo took the name", {"seed/todo": {"category": "Risk Modeling", "id": 9}},
             [("Risk Modeling", "seed/todo", 9)]),
        ):
            with self.subTest(case):
                listed, readmes, log = self.collect_with_discovery(
                    data, {self.SEED: {"category": "Source Lists", "id": 1}, **curated},
                    {self.SEED: node, "seed/todo": node}, {self.SEED: taker, "seed/todo": taker}, seeds=[self.SEED],
                    readme="- [Spam](https://github.com/spam/bot)", by_id=by_id)
                self.assertEqual(listed, sorted(expected + [("Source Lists", "seed/awesome-quant-v2", 1)]))
                self.assertEqual(readmes, [])
                self.assertIn(f"::warning::Seed list {self.SEED} now belongs to another repo", log)

    def test_a_curated_repo_renamed_to_a_name_another_repo_left_keeps_its_section(self):
        """The refresh can find a curated repo under a name another repo left in the same run, a rename it follows
        too. The curated repo's new name isn't handled as the other repo's old one: the curated repo is curated
        under it, whether its saved record, the refresh's lookup of that record by its id, or the curated pass finds it
        there (#44)."""
        node = gql_node(1, "c/new", stars=15, description=self.ARB_DESC)
        moved = gm.graphql_repo_to_record(node)
        mine = saved_record("c/mid", id=1, stars=15, stargazers_count=15, description=self.ARB_DESC)
        under_another = dict(mine, full_name="a/two", html_url="https://github.com/a/two")
        other = {7: rest_repo(7, "p/other")}
        for case, saved, table, rest, by_id, also in (
            ("its saved record is refreshed under it", {"Risk Modeling": [mine]},
             {"c/old": "ERROR", "c/mid": node, "c/new": node}, {"c/old": None}, other, []),
            ("it has no saved record", {}, {"c/old": node, "c/new": node}, {"c/new": moved}, other, []),
            # The refresh moves its record there by its id: the record is under a name another repo has now.
            ("its saved record, under another repo's name, is looked up by its id",
             {"Risk Modeling": [under_another], "Data and Feeds": [saved_record("a/two", id=8)]},
             {"c/old": "ERROR", "a/two": gql_node(8, "a/two"), "c/new": node}, {"c/old": None},
             {**other, 1: rest_repo(1, "c/new", stars=15, description=self.ARB_DESC)},
             [("Backtesting", "a/two", 8)]),
        ):
            with (
                self.subTest(case),
                mock.patch.object(ur.requests, "get", FakeRestById(by_id)),
                contextlib.redirect_stderr(io.StringIO()),
            ):
                final, _ = self.run_collect({"Backtesting": [saved_record("c/new", id=7)], **saved},
                                            {"c/old": {"category": "Risk Modeling", "id": 1}}, [],
                                            self.TOKEN_HEADERS, table, rest=rest)
                listed = sorted((cat, r["full_name"], r["id"]) for cat, repos in final.items() for r in repos)
                self.assertEqual(listed, sorted([("Backtesting", "p/other", 7), ("Risk Modeling", "c/new", 1)] + also))

    def test_a_stale_record_doesnt_replace_the_refreshed_record_of_the_repo_now_under_its_name(self):
        """A repo can rename itself to a name another listed repo has left. When the refresh follows that rename and
        can't look the name up, both records have the name, and its URL: the refreshed record is listed, whichever
        comes first in the saved data. The stale one, when it passes the checks on its own, is kept in Candidates to
        Review, so it's saved and the next run looks it up again, by its id as another repo has the name, and lists it
        under its new name. A record of the same repo isn't kept. A run that can't look the name up, or has no token,
        looks the kept record up by its id too. If that fails, it keeps the record again, rather than list it where the
        other repo's record is listed under the same URL, until a run finds its repo (#44)."""
        stale = saved_record("a/n2", id=9, stars=30, stargazers_count=30)
        holder = saved_record("a/n3", id=7, stars=400, stargazers_count=400)
        copy = saved_record("a/n2", id=7, stars=400, stargazers_count=400)
        weak = saved_record("a/n2", id=9, stars=3, stargazers_count=3)
        engine = saved_record("owner/engine", id=5)
        for case, records, kept in (
            ("the stale record last", [holder, stale], [("a/n2", 9)]),
            ("the stale record first", [stale, holder], [("a/n2", 9)]),
            ("a stale copy of the same repo, last", [holder, copy], []),
            ("a stale copy of the same repo, first", [copy, holder], []),
            ("the stale record fails the checks on its own", [holder, weak], []),
        ):
            with self.subTest(case):
                with mock.patch.object(ur.requests, "get", FakeRestById({})), \
                        contextlib.redirect_stderr(io.StringIO()):
                    final, _ = self.run_collect({"Backtesting": records + [engine]}, {}, [], self.TOKEN_HEADERS,
                                                {"a/n3": gql_node(7, "a/n2", stars=400), "a/n2": "ERROR",
                                                 "owner/engine": gql_node(5, "owner/engine")})
                    ur.save_data(final)
                self.assertEqual([(r["full_name"], r["id"], r.get("_cached")) for r in final["Backtesting"]],
                                 [("a/n2", 7, None), ("owner/engine", 5, None)])
                self.assertEqual([(r["full_name"], r["id"]) for r in final["Candidates to Review"]], kept)
                if not kept:
                    continue
                saved = json.loads(ur.DATA_PATH.read_text(encoding="utf-8"))
                candidates = json.loads(ur.CANDIDATES_JSON_PATH.read_text(encoding="utf-8"))
                self.assertEqual([(c["full_name"], c["id"], c.get("saved_under_taken_name")) for c in candidates],
                                 [("a/n2", 9, True)])
                # Run 2 loads what run 1 saved: every lookup works, or the lookup of a/n2 fails, or the run has no
                # token, and then run 3 loads what run 2 saved, and every lookup works.
                works = (self.TOKEN_HEADERS, {"a/n2": gql_node(7, "a/n2", stars=400),
                                              "owner/engine": gql_node(5, "owner/engine")},
                         {9: rest_repo(9, "u/moved", stars=30)})
                found = [("Backtesting", "a/n2", 7), ("Backtesting", "owner/engine", 5), ("Backtesting", "u/moved", 9)]
                again = [("Backtesting", "a/n2", 7), ("Backtesting", "owner/engine", 5),
                         ("Candidates to Review", "a/n2", 9)]
                unanswered = (self.TOKEN_HEADERS, {"a/n2": "ERROR", "owner/engine": gql_node(5, "owner/engine")})
                for variant, runs in (
                    ("every lookup works", [(works, found, [9])]),
                    ("the lookup of a/n2 fails", [((*unanswered, works[2]), found, [9])]),
                    ("the lookup of a/n2 and the one by id fail",
                     [((*unanswered, {9: 500}), again, [9]), (works, found, [9])]),
                    ("no token", [(({}, {}, works[2]), found, [9])]),
                    ("no token, and the lookup by id fails", [(({}, {}, {9: 500}), again, [9]), (works, found, [9])]),
                ):
                    run_saved, run_candidates = saved, candidates
                    for number, ((headers, table, answers), listed, ids) in enumerate(runs, start=2):
                        with self.subTest(case, run_2=variant, run=number):
                            by_id = FakeRestById(answers)
                            with mock.patch.object(ur.requests, "get", by_id), \
                                    contextlib.redirect_stderr(io.StringIO()):
                                later, _ = self.run_collect(run_saved, {}, [], headers, table,
                                                            candidates=run_candidates)
                                ur.save_data(later)
                            self.assertEqual(sorted((cat, r["full_name"], r["id"]) for cat, repos in later.items()
                                                    for r in repos), listed)
                            self.assertEqual(by_id.ids, ids)
                            run_saved = json.loads(ur.DATA_PATH.read_text(encoding="utf-8"))
                            run_candidates = json.loads(ur.CANDIDATES_JSON_PATH.read_text(encoding="utf-8"))
                            self.assertEqual([(c["full_name"], c["id"], c.get("saved_under_taken_name"))
                                              for c in run_candidates], [("a/n2", 9, True)] if listed == again else [])

    def test_a_kept_record_is_saved_beside_the_candidate_listed_under_its_url(self):
        """A stale record kept for the next run's lookup has the URL of the record listed in its place, an answer of
        this run for the repo that has its name now. When no section's rules match either repo, both are in Candidates
        to Review under that URL: the kept record is saved beside the other, not dropped for it, and the next run
        finds its repo by its id. Whether the other repo's record is saved under the name too, the other repo renamed
        itself to the name, or a seed list links the other repo by an old name (#44)."""
        unmatched = "Systematic Trading in python"  # it passes the checks, and no section's rules match it
        stale = saved_record("a/n2", id=9, stars=30, stargazers_count=30,
                             description="Realtime Data From National Stock Exchange (India)")
        holder = gql_node(7, "a/n2", stars=400, description=unmatched)
        renamed = saved_record("a/n3", id=7, stars=400, stargazers_count=400, description=unmatched)
        same = saved_record("o/same", id=3)
        seed_meta = {"full_name": self.SEED, "html_url": f"https://github.com/{self.SEED}", "id": 4,
                     "description": "A curated list of quant trading resources", "stargazers_count": 900}
        for case, records, table, seeds, by_id in (
            ("the other repo's record is saved under the name",
             [saved_record("a/n2", id=7, stars=400, stargazers_count=400), stale], {"a/n2": holder}, [], {9: 500}),
            ("the other repo renamed itself to the name, saved first", [renamed, stale],
             {"a/n3": holder, "a/n2": "ERROR"}, [], {}),
            ("the other repo renamed itself to the name, saved last", [stale, renamed],
             {"a/n3": holder, "a/n2": "ERROR"}, [], {}),
            ("a seed list links the other repo by an old name", [stale], {"a/n2": holder, "a/old": holder},
             [self.SEED], {9: 500}),
        ):
            with self.subTest(case):
                listed, _, _ = self.collect_with_discovery(
                    {"Backtesting": [dict(record) for record in records] + [dict(same)]}, {},
                    dict(table, **{"o/same": gql_node(3, "o/same")}), {self.SEED: seed_meta}, seeds=seeds,
                    readme="- [Y](https://github.com/a/old)", by_id=by_id, save=True)
                self.assertEqual([row for row in listed if row[2] in (7, 9)],
                                 [("Candidates to Review", "a/n2", 7), ("Candidates to Review", "a/n2", 9)])
                saved = json.loads(ur.DATA_PATH.read_text(encoding="utf-8"))
                candidates = json.loads(ur.CANDIDATES_JSON_PATH.read_text(encoding="utf-8"))
                self.assertEqual(sorted((c["full_name"], c["id"], c.get("saved_under_taken_name")) for c in candidates),
                                 [("a/n2", 7, None), ("a/n2", 9, True)])
                # Run 2 loads what run 1 saved, and every lookup works.
                by_id = FakeRestById({9: rest_repo(9, "u/moved", stars=30, description=stale["description"])})
                with mock.patch.object(ur.requests, "get", by_id), contextlib.redirect_stderr(io.StringIO()):
                    table2 = {"a/n2": holder, "o/same": gql_node(3, "o/same"),
                              self.SEED: gql_node(4, self.SEED, description=seed_meta["description"])}
                    second, _ = self.run_collect(saved, {}, [], self.TOKEN_HEADERS, table2, candidates=candidates)
                self.assertEqual(sorted((cat, r["full_name"], r["id"]) for cat, repos in second.items() for r in repos
                                        if r["id"] in (7, 9)),
                                 [("Candidates to Review", "a/n2", 7), ("Candidates to Review", "u/moved", 9)])
                self.assertEqual(by_id.ids, [9])

    def test_a_curated_repos_record_under_a_name_another_repo_has_now_isnt_listed(self):
        """A curated repo's saved record can keep a name the repo has left for another repo, when the refresh can't
        look the curated repo up. The refresh knows the name is another repo's now: its lookup of the name found that
        repo and its lookup by id failed, or another record it updated has the name. The record isn't listed, as its
        link would open the other repo, and doesn't keep that repo from being listed. The curated pass looks the
        curated name up, and when another repo has it, the curated repo by its id, and lists it under its new name;
        the run warns that the entry needs updating. When the lookup of the name fails, the run looks the curated
        repo up by its id after the curated pass (#44)."""
        other = gql_node(2, "foo/bar", description="Another repo, created under the old name")
        cases = (
            # The refresh's lookup by id fails, and the curated pass's works.
            ("its lookup by id fails",
             {"Risk Modeling": [saved_record("foo/bar", id=1, description=self.ARB_DESC)],
              "Backtesting": [saved_record("owner/engine", id=5)]},
             {"foo/bar": {"category": "Risk Modeling", "id": 1}},
             {"foo/bar": other, "owner/engine": gql_node(5, "owner/engine")},
             {"foo/bar": gm.graphql_repo_to_record(other)},
             (500, rest_repo(1, "foo/bar-legacy", description=self.ARB_DESC)), [1, 1],
             [("Backtesting", "owner/engine", 5), ("Risk Modeling", "foo/bar-legacy", 1)],
             "Curated name foo/bar now belongs to repo id 2, not its curated id 1, so the entry for foo/bar follows "
             "repo 1, now named foo/bar-legacy."),
            # In a section before the curated repo's, another repo's record is refreshed under a name the curated
            # repo's record, which keeps its saved data, still has. That name isn't curated, so the run doesn't warn.
            ("another record the refresh updated has the name",
             {"Backtesting": [saved_record("z/seven", id=7, stars=500, stargazers_count=500)],
              "Risk Modeling": [saved_record("a/mid", id=1, stars=400, stargazers_count=400,
                                             description=self.ARB_DESC)]},
             {"a/old": {"category": "Risk Modeling", "id": 1}},
             {"a/old": "ERROR", "a/mid": "ERROR", "z/seven": gql_node(7, "a/mid", stars=500)}, {"a/old": None},
             rest_repo(1, "a/new", stars=400, description=self.ARB_DESC), [1],
             [("Backtesting", "a/mid", 7), ("Risk Modeling", "a/new", 1)], None),
        )
        for case, data, curated, table, rest, by_id_answer, ids, expected, warning in cases:
            by_id = FakeRestById({1: by_id_answer})
            with (
                self.subTest(case),
                mock.patch.object(ur.requests, "get", by_id),
                contextlib.redirect_stderr(io.StringIO()) as log,
            ):
                final, _ = self.run_collect(data, curated, [], self.TOKEN_HEADERS, table, rest=rest)
                listed = sorted((cat, r["full_name"], r["id"]) for cat, repos in final.items() for r in repos)
                self.assertEqual(listed, expected)
                self.assertEqual(by_id.ids, ids)
                # Each case warns about its own entry at most once, and no warning asks for it to be removed.
                (name,) = curated
                self.assertEqual(log.getvalue().count(f"entry for {name}"), 1 if warning else 0)
                if warning:
                    self.assertIn(f"::warning::{warning}", log.getvalue())
                self.assertNotIn("Update or remove", log.getvalue())

    def test_a_curated_repo_keeps_its_new_name_whatever_the_order_of_the_saved_records(self):
        """Another repo's record can keep a name the curated repo has taken since, when the refresh can't look that
        repo up, and come before the curated repo's record in the saved data, as a section before the curated one
        does. The curated repo, which the refresh found under the name, is listed in its section, and the other
        record isn't: it's kept in Candidates to Review, so it's saved and the next run looks it up again (#44)."""
        moved = gql_node(1, "a/new", stars=400, description=self.ARB_DESC)
        other = saved_record("a/new", id=9, stars=30, stargazers_count=30)
        mine = saved_record("w/mid", id=1, description=self.ARB_DESC)
        for failure, table in (("its lookup by name fails", {"a/old": "ERROR", "w/mid": moved, "a/new": "ERROR"}),
                               ("its lookup by id fails", {"a/old": "ERROR", "w/mid": moved, "a/new": moved})):
            for order, data in (("first", {"Backtesting": [other], "Risk Modeling": [mine]}),
                                ("last", {"Risk Modeling": [mine], "Backtesting": [other]})):
                with (
                    self.subTest(failure=failure, other_record=order),
                    mock.patch.object(ur.requests, "get", FakeRestById({9: 500})),
                    contextlib.redirect_stderr(io.StringIO()),
                ):
                    final, _ = self.run_collect(data, {"a/old": {"category": "Risk Modeling", "id": 1}}, [],
                                                self.TOKEN_HEADERS, table, rest={"a/old": None})
                    listed = sorted((cat, r["full_name"], r["id"]) for cat, repos in final.items() for r in repos)
                    self.assertEqual(listed, [("Candidates to Review", "a/new", 9), ("Risk Modeling", "a/new", 1)])

    def test_a_curated_repo_saved_under_its_name_beside_another_repos_record_keeps_its_section(self):
        """The saved data can hold two records under one name: the curated repo's, which has the name now, and
        another repo's, which had it. Whichever is saved first, the refresh updates the curated repo's record with the
        name's answer and looks the other repo up by its id for its own record. When that lookup fails, the curated
        repo is listed in its section, and the other record isn't: it's kept in Candidates to Review (#44)."""
        mine = saved_record("a/new", id=1, stars=15, stargazers_count=15, description=self.ARB_DESC)
        other = saved_record("a/new", id=9, stars=30, stargazers_count=30)
        engine = saved_record("owner/engine", id=5)
        table = {"a/old": "ERROR", "a/new": gql_node(1, "a/new", stars=15, description=self.ARB_DESC),
                 "owner/engine": gql_node(5, "owner/engine")}
        for order, data in (
            ("the curated repo's record first", {"Risk Modeling": [mine], "Backtesting": [engine, other]}),
            ("the curated repo's record last", {"Backtesting": [engine, other], "Risk Modeling": [mine]}),
        ):
            kept, ids = [("Candidates to Review", "a/new", 9)], [9]
            by_id = FakeRestById({9: 500})
            with (
                self.subTest(order),
                mock.patch.object(ur.requests, "get", by_id),
                contextlib.redirect_stderr(io.StringIO()),
            ):
                final, _ = self.run_collect(data, {"a/old": {"category": "Risk Modeling", "id": 1}}, [],
                                            self.TOKEN_HEADERS, table, rest={"a/old": None})
                listed = sorted((cat, r["full_name"], r["id"]) for cat, repos in final.items() for r in repos)
                self.assertEqual(listed, sorted([("Backtesting", "owner/engine", 5), ("Risk Modeling", "a/new", 1)]
                                                + kept))
                self.assertEqual(by_id.ids, ids)

    def test_an_uncurated_record_under_a_name_curated_for_another_repo_is_kept_for_the_next_run(self):
        """An uncurated repo's saved record can keep a name a curated repo has taken since, when the refresh can't look
        the uncurated repo up by its id, or the run has no token. The run curates the name for the curated repo by its
        id: by the refresh's rename, by the curated repo's record the refresh found under the name, by the curated
        repo's own saved record under it, or by the curated pass. So the record isn't listed, as its link opens the
        curated repo. It's kept in Candidates to Review instead, so it's saved, and the next run looks it up again, by
        its id as another repo has the name, and lists it under its new name. That lookup doesn't touch the curated
        repo's record under the name, so the curated repo stays listed in its section whatever else that run fails to
        look up, and whether or not GitHub still has the other repo (#44)."""
        opt = "Options pricing library with Black-Scholes, implied volatility and Greeks"
        curated = {"a/old": {"category": "Risk Modeling", "id": 1}}
        mine = gql_node(1, "a/new", stars=300, description=self.ARB_DESC)
        mine_rest = rest_repo(1, "a/new", stars=300, description=self.ARB_DESC)
        other = saved_record("a/new", id=9, stars=400, stargazers_count=400, description=opt)
        self.assertFalse(ur.is_bad_repo(dict(other)))  # it passes the checks on its own
        engine = gql_node(5, "z/engine", stars=500)
        good_table = {"a/old": mine, "a/new": mine, "a/mid": mine, "z/engine": engine,
                      "x/moved": gql_node(9, "x/moved", stars=400, description=opt)}
        rest = {"a/old": mine_rest, "a/new": mine_rest, "a/mid": mine_rest}
        for case, data, headers, table in (
            ("the refresh follows the entry's name", {"Derivatives & Options Pricing": [other]}, self.TOKEN_HEADERS,
             {"a/old": mine, "a/new": mine}),
            ("the refresh finds the curated repo's record renamed",
             {"Risk Modeling": [saved_record("a/mid", id=1, stars=300, stargazers_count=300,
                                             description=self.ARB_DESC)],
              "Derivatives & Options Pricing": [other]},
             self.TOKEN_HEADERS, {"a/old": "ERROR", "a/mid": mine, "a/new": mine}),
            ("the curated repo's record is saved under the name",
             {"Backtesting": [saved_record("z/engine", id=5, stars=500, stargazers_count=500)],
              "Risk Modeling": [saved_record("a/new", id=1, stars=300, stargazers_count=300,
                                             description=self.ARB_DESC)],
              "Derivatives & Options Pricing": [other]},
             self.TOKEN_HEADERS, {"a/old": "ERROR", "a/new": "ERROR", "z/engine": engine}),
            ("no token", {"Derivatives & Options Pricing": [other]}, {}, {}),
        ):
            with self.subTest(case):
                by_id = FakeRestById({9: 500})
                with mock.patch.object(ur.requests, "get", by_id), contextlib.redirect_stderr(io.StringIO()):
                    first, _ = self.run_collect(data, curated, [], headers, table, rest=rest)
                    ur.save_data(first)
                log = ur.CANDIDATES_MD_PATH.read_text(encoding="utf-8")
                saved = json.loads(ur.DATA_PATH.read_text(encoding="utf-8"))
                candidates = json.loads(ur.CANDIDATES_JSON_PATH.read_text(encoding="utf-8"))
                listed = sorted((cat, r["full_name"], r["id"]) for cat, repos in first.items() for r in repos
                                if r["id"] in (1, 9))
                self.assertEqual(listed, [("Candidates to Review", "a/new", 9), ("Risk Modeling", "a/new", 1)])
                self.assertIn("\n## Saved under another repo's name\n", log)
                self.assertIn("- [a/new](https://github.com/a/new) — Options pricing library", log)
                self.assertEqual([(c["full_name"], c["id"]) for c in candidates], [("a/new", 9)])
            # The saved data passes the daily job's check that each curated id is the id of a repo saved under its
            # name, after the entry is renamed to the curated repo's new name too.
            renamed_entry = {"a/new": {"category": "Risk Modeling", "id": 1}}
            for entries in (curated, renamed_entry):
                self.assertEqual(wrong_curated_ids({name: entry["id"] for name, entry in entries.items()},
                                                   ur.load_saved_records(ur.DATA_PATH) + candidates), {})
            # Run 2 loads what run 1 saved.
            moved = rest_repo(9, "x/moved", stars=400, description=opt)
            found = [("Derivatives & Options Pricing", "x/moved", 9)]
            for variant, entries, answer, table2, rest2, other_listed in (
                ("every lookup works", curated, moved, good_table, rest, found),
                ("the curated pass's lookup of a/new fails", curated, moved, good_table, dict(rest, **{"a/new": None}),
                 found),
                ("the lookup of a/old fails", curated, moved, dict(good_table, **{"a/old": "ERROR"}), rest, found),
                ("the other repo is gone, and the curated pass's lookup of a/new fails", curated, 404, good_table,
                 dict(rest, **{"a/new": None}), []),
                ("the entry is renamed to a/new", renamed_entry, moved, good_table, rest, found),
                ("the entry is renamed to a/new, and the other repo's lookup fails again", renamed_entry, 500,
                 good_table, rest, [("Candidates to Review", "a/new", 9)]),
            ):
                with self.subTest(case, run_2=variant):
                    by_id = FakeRestById({9: answer})
                    with mock.patch.object(ur.requests, "get", by_id), contextlib.redirect_stderr(io.StringIO()):
                        second, _ = self.run_collect(saved, entries, [], self.TOKEN_HEADERS, table2, rest=rest2,
                                                     candidates=candidates)
                        ur.save_data(second)
                    listed = sorted((cat, r["full_name"], r["id"]) for cat, repos in second.items() for r in repos
                                    if r["id"] in (1, 9))
                    self.assertEqual(listed, sorted(other_listed + [("Risk Modeling", "a/new", 1)]))
                    self.assertEqual(by_id.ids, [9])
                    self.assertEqual(wrong_curated_ids({name: entry["id"] for name, entry in entries.items()},
                                                       ur.load_saved_records(ur.DATA_PATH)
                                                       + ur.load_saved_records(ur.CANDIDATES_JSON_PATH)), {})
                    kept_again = [("a/new", 9, True)] if ("Candidates to Review", "a/new", 9) in other_listed else []
                    self.assertEqual([(c["full_name"], c["id"], c.get("saved_under_taken_name")) for c in
                                      json.loads(ur.CANDIDATES_JSON_PATH.read_text(encoding="utf-8"))], kept_again)

    def test_a_record_kept_under_an_entrys_name_is_kept_again_once_the_curated_repo_leaves_the_name(self):
        """After an entry is renamed to its repo's new name, another repo's record can be kept under that name, for the
        next run's lookup: the curated repo took the name from it. The curated repo can leave the name too. A run that
        can't look the kept record's repo up keeps it again, with its mark, under the entry's name: the daily job's
        data test doesn't take it for a record of the repo with the curated name, as the curated repo's record isn't
        saved under it any more. Whether the name redirects to the curated repo or another repo has it, and whether
        the refresh finds the curated repo by its id or a later lookup does. A blocked repo's lookup fails every day
        (#44)."""
        opt = "Options pricing library with Black-Scholes, implied volatility and Greeks"
        entry = {"a/new": {"category": "Risk Modeling", "id": 1}}
        data = {"Risk Modeling": [saved_record("a/new", id=1, stars=300, stargazers_count=300,
                                               description=self.ARB_DESC)],
                "Backtesting": [saved_record("z/engine", id=5, stars=500, stargazers_count=500)]}
        kept = saved_record("a/new", id=9, stars=400, stargazers_count=400, description=opt,
                            saved_under_taken_name=True)
        engine = gql_node(5, "z/engine", stars=500)
        newer = gql_node(1, "a/newer", stars=300, description=self.ARB_DESC)
        newer_rest = rest_repo(1, "a/newer", stars=300, description=self.ARB_DESC)
        taker = gql_node(7, "a/new", stars=5, description="A to-do list app")
        taker_rest = rest_repo(7, "a/new", stars=5, description="A to-do list app")
        for case, table, rest, by_id in (
            ("a/new redirects to the curated repo", {"a/new": newer, "z/engine": engine}, {}, {9: 500}),
            ("a/new redirects to the curated repo, and the kept record's repo is blocked",
             {"a/new": newer, "z/engine": engine}, {}, {9: 451}),
            ("another repo took a/new", {"a/new": taker, "z/engine": engine}, {}, {1: newer_rest, 9: 500}),
            ("another repo took a/new, and the refresh's lookup of the curated repo by its id fails",
             {"a/new": taker, "z/engine": engine}, {"a/new": taker_rest}, {1: (500, newer_rest), 9: 500}),
        ):
            with self.subTest(case):
                with mock.patch.object(ur.requests, "get", FakeRestById(by_id)), \
                        contextlib.redirect_stderr(io.StringIO()):
                    final, _ = self.run_collect(json.loads(json.dumps(data)), entry, [], self.TOKEN_HEADERS, table,
                                                rest=rest, candidates=[dict(kept)])
                    ur.save_data(final)
                self.assertEqual(sorted((cat, r["full_name"], r["id"]) for cat, repos in final.items() for r in repos
                                        if r["id"] in (1, 9)),
                                 [("Candidates to Review", "a/new", 9), ("Risk Modeling", "a/newer", 1)])
                candidates = json.loads(ur.CANDIDATES_JSON_PATH.read_text(encoding="utf-8"))
                self.assertEqual([(c["full_name"], c["id"], c.get("saved_under_taken_name")) for c in candidates],
                                 [("a/new", 9, True)])
                self.assertEqual(wrong_curated_ids({"a/new": 1}, ur.load_saved_records(ur.DATA_PATH)
                                                   + ur.load_saved_records(ur.CANDIDATES_JSON_PATH)), {})

    def test_a_kept_record_of_a_repo_curated_since_is_treated_as_the_curated_repos_record(self):
        """A maintainer can curate a repo from Candidates to Review whose record a run kept for another lookup, with
        its mark. A run whose refresh can't update the record treats it as the curated repo's record: it isn't kept for
        the lookup again, as only an uncurated record is, but held back, as its name is another repo's, and looked up
        by its id, which lists the repo in its entry's section under its new name. If that lookup fails too, the run
        warns (#44)."""
        opt = "Options pricing library with Black-Scholes, implied volatility and Greeks"
        entries = {"a/new": {"category": "Risk Modeling", "id": 1},
                   "x/options": {"category": "Derivatives & Options Pricing", "id": 9}}
        data = {"Risk Modeling": [saved_record("a/new", id=1, stars=300, stargazers_count=300,
                                               description=self.ARB_DESC)],
                "Backtesting": [saved_record("z/engine", id=5, stars=500, stargazers_count=500)]}
        kept = saved_record("a/new", id=9, stars=400, stargazers_count=400, description=opt,
                            saved_under_taken_name=True)
        table = {"a/new": gql_node(1, "a/new", stars=300, description=self.ARB_DESC),
                 "z/engine": gql_node(5, "z/engine", stars=500), "x/options": "ERROR"}
        moved = rest_repo(9, "x/options", stars=400, description=opt)
        for case, by_id, listed in (
            ("the lookup by id finds the repo", {9: (500, moved)},
             [("Derivatives & Options Pricing", "x/options", 9), ("Risk Modeling", "a/new", 1)]),
            ("every lookup of the repo fails", {9: 500}, [("Risk Modeling", "a/new", 1)]),
        ):
            with self.subTest(case):
                with mock.patch.object(ur.requests, "get", FakeRestById(by_id)), \
                        contextlib.redirect_stderr(io.StringIO()) as log:
                    final, _ = self.run_collect(json.loads(json.dumps(data)), entries, [], self.TOKEN_HEADERS, table,
                                                rest={"x/options": None}, candidates=[dict(kept)])
                self.assertEqual(sorted((cat, r["full_name"], r["id"]) for cat, repos in final.items() for r in repos
                                        if r["id"] in (1, 9)), listed)
                warnings = [line for line in log.getvalue().splitlines()
                            if "::warning::" in line and "x/options" in line]
                self.assertEqual(len(warnings), 0 if len(listed) == 2 else 1, warnings)

    def test_a_kept_record_of_a_repo_curated_since_never_takes_the_place_of_the_repo_under_its_name(self):
        """A maintainer can curate a repo whose record a run kept under another repo's name. A run that can't look that
        name up doesn't list the record by its id under the name, in the place of the saved record of the repo that has
        it: that repo would be lost from the README and the saved data. The curated repo is looked up by its id
        instead, and listed under its new name, by the refresh or, if that lookup fails, once more after the curated
        pass. If every lookup of it fails, it isn't listed, with a warning. With a token or without one (#44)."""
        entry = {"u/moved": {"category": "Derivatives & Options Pricing", "id": 9}}
        data = {"Backtesting": [saved_record("a/n2", id=7, stars=400, stargazers_count=400),
                                saved_record("owner/engine", id=5)]}
        kept = saved_record("a/n2", id=9, stars=30, stargazers_count=30, saved_under_taken_name=True)
        failing = {"a/n2": "ERROR", "u/moved": "ERROR", "owner/engine": gql_node(5, "owner/engine")}
        moved = rest_repo(9, "u/moved", stars=30)
        others = [("Backtesting", "a/n2", 7), ("Backtesting", "owner/engine", 5)]
        pinned = [("Derivatives & Options Pricing", "u/moved", 9)]
        for (run, headers, table), (case, answer, ids, listed) in itertools.product(
            (("two failed batches", self.TOKEN_HEADERS, failing), ("no token", {}, {})),
            (("the refresh's lookup by id finds it", moved, [9], others + pinned),
             ("only the last lookup by id finds it", (500, moved), [9, 9], others + pinned),
             ("every lookup of it fails", 500, [9, 9], others)),
        ):
            with self.subTest(run=run, case=case):
                by_id = FakeRestById({9: answer})
                with mock.patch.object(ur.requests, "get", by_id), contextlib.redirect_stderr(io.StringIO()) as log:
                    final, _ = self.run_collect(json.loads(json.dumps(data)), entry, [], headers, table,
                                                rest={"u/moved": None}, candidates=[dict(kept)])
                    ur.save_data(final)
                self.assertEqual(sorted((cat, r["full_name"], r["id"]) for cat, repos in final.items() for r in repos),
                                 listed)
                self.assertEqual(by_id.ids, ids)
                saved = json.loads(ur.DATA_PATH.read_text(encoding="utf-8"))
                self.assertEqual(sorted(r["id"] for repos in saved.values() for r in repos),
                                 sorted(repo_id for _, _, repo_id in listed))
                warnings = [line for line in log.getvalue().splitlines() if "u/moved" in line and "::warning::" in line]
                self.assertEqual(warnings, [] if listed != others else [
                    "::warning::a/n2, the name the curated repo for u/moved was saved under, now belongs to another "
                    "repo, or did when an earlier run kept that record, and the lookup of the curated repo by its id, "
                    "9, failed, so it isn't listed. If it was renamed, update the entry for u/moved in "
                    "data/curated_mappings.json."])

    def test_a_kept_record_of_a_repo_curated_since_is_looked_up_again_when_no_repo_has_its_name(self):
        """The repo that had a kept record's name can be deleted since. If the record's repo is curated by then, and the
        refresh's lookup of it by its id fails, it's looked up once more after the curated pass, and listed under its
        new name, not under one whose link opens nothing. If that lookup fails too, the saved record is listed, as for
        any curated repo held back, with a warning (#44)."""
        entry = {"x/options": {"category": "Derivatives & Options Pricing", "id": 9}}
        kept = saved_record("a/took", id=9, stars=30, stargazers_count=30, saved_under_taken_name=True)
        table = {"a/took": None, "x/options": "ERROR", "owner/engine": gql_node(5, "owner/engine")}
        for case, answer, name, warned in (
            ("the last lookup finds it", (500, rest_repo(9, "x/options", stars=30)), "x/options", False),
            ("every lookup of it fails", 500, "a/took", True),
        ):
            with self.subTest(case):
                by_id = FakeRestById({9: answer})
                with mock.patch.object(ur.requests, "get", by_id), contextlib.redirect_stderr(io.StringIO()) as log:
                    final, _ = self.run_collect({"Backtesting": [saved_record("owner/engine", id=5)]}, entry, [],
                                                self.TOKEN_HEADERS, table, rest={"x/options": None},
                                                candidates=[dict(kept)])
                self.assertEqual(by_id.ids, [9, 9])
                self.assertEqual([(r["full_name"], r["id"]) for r in final["Derivatives & Options Pricing"]],
                                 [(name, 9)])
                self.assertEqual("::warning::a/took, the name the curated repo for x/options was saved under, now "
                                 "belongs to another repo, or did when an earlier run kept that record, and the lookup "
                                 "of the curated repo by its id, 9, failed, so its saved record is listed, with a link "
                                 "that may open another repo, or nothing, until a run finds it."
                                 in log.getvalue(), warned)

    def test_the_warning_for_a_kept_record_of_a_repo_curated_since_says_what_the_run_found(self):
        """If every lookup of a repo curated since its record was kept fails, the run warns that the record's name
        belongs to another repo when this run's refresh found it so, by the name's own lookup or as the new name of
        another saved repo. Otherwise it says that an earlier run did (#44)."""
        entry = {"x/options": {"category": "Derivatives & Options Pricing", "id": 9}}
        kept = saved_record("a/new", id=9, stars=30, stargazers_count=30, saved_under_taken_name=True)
        holder = gql_node(7, "a/new", stars=400)
        for case, table, found in (
            ("the name's lookup finds another repo", {"a/new": holder, "a/prev": gql_node(7, "a/prev")}, True),
            ("another saved repo has the name now", {"a/new": "ERROR", "a/prev": holder}, True),
            ("the run can't tell", {"a/new": "ERROR", "a/prev": gql_node(7, "a/prev")}, False),
        ):
            with self.subTest(case):
                with mock.patch.object(ur.requests, "get", FakeRestById({9: 500})), \
                        contextlib.redirect_stderr(io.StringIO()) as log:
                    self.run_collect({"Backtesting": [saved_record("a/prev", id=7, stars=400, stargazers_count=400)]},
                                     entry, [], self.TOKEN_HEADERS, dict(table, **{"x/options": "ERROR"}),
                                     rest={"x/options": None}, candidates=[dict(kept)])
                now = "now belongs to another repo, and the lookup of the curated repo by its id, 9, failed"
                earlier = "now belongs to another repo, or did when an earlier run kept that record, and the lookup"
                self.assertEqual((now in log.getvalue(), earlier in log.getvalue()), (found, not found))

    def test_a_kept_record_of_a_repo_curated_since_under_its_saved_name_is_listed_as_any_curated_record(self):
        """A record can be kept though its repo does have its name, as when another repo's stale record claimed the
        name. If a maintainer then curates the repo by its id under that name, a run that can't look it up lists the
        record in its entry's section, credited with the seed lists that link it, without a warning that the name is
        another repo's (#42, #44)."""
        kept = saved_record("a/new", id=9, stars=400, stargazers_count=400, saved_under_taken_name=True)
        final, _, _ = self.run_seed_pass(
            {"seed/one": "https://github.com/a/new"},
            {"Backtesting": [saved_record("owner/engine", id=5)], "Candidates to Review": [kept]},
            table={"a/new": "ERROR", "owner/engine": gql_node(5, "owner/engine")},
            curated={"a/new": {"category": "Risk Modeling", "id": 9}}, by_id={9: 500})
        self.assertEqual([(r["full_name"], r["id"], r["seed_sources"]) for r in final["Risk Modeling"]],
                         [("a/new", 9, ["seed/one"])])
        self.assertNotIn("a/new, the name the curated repo", self.seed_pass_log)
        self.assertNotIn("Curated name a/new", self.seed_pass_log)

    def test_a_kept_record_of_a_repo_curated_since_is_credited_with_the_seed_lists_that_link_it(self):
        """A kept record whose repo has been curated since isn't kept for a lookup any more once the lookup after the
        curated pass finds the repo: it's credited with the seed lists that link the repo's name, as any listed record
        is, on that run (#42, #44)."""
        opt = "Options pricing library with Black-Scholes, implied volatility and Greeks"
        kept = saved_record("a/new", id=9, stars=400, stargazers_count=400, description=opt,
                            saved_under_taken_name=True)
        final, _, _ = self.run_seed_pass(
            {"seed/one": "https://github.com/x/options"},
            {"Risk Modeling": [saved_record("a/new", id=1, stars=300, stargazers_count=300,
                                            description=self.ARB_DESC)],
             "Candidates to Review": [kept]},
            table={"a/new": gql_node(1, "a/new", stars=300, description=self.ARB_DESC), "x/options": "ERROR"},
            curated={"a/new": {"category": "Risk Modeling", "id": 1},
                     "x/options": {"category": "Derivatives & Options Pricing", "id": 9}},
            by_id={9: (500, rest_repo(9, "x/options", stars=400, description=opt))}, rest={"x/options": None})
        rows = final["Derivatives & Options Pricing"]
        self.assertEqual([(r["full_name"], r["id"], r["seed_sources"]) for r in rows], [("x/options", 9, ["seed/one"])])
        self.assertNotIn("saved_under_taken_name", rows[0])

    def test_a_repo_kept_for_another_repos_stale_record_is_listed_once_nothing_claims_its_name(self):
        """A curated repo's stale record can curate a name by its id on a run that can't look the name up, and the
        record of the repo that has the name is kept for another lookup. The next run looks that repo up by its id when
        it can't look the name up either, or has no token, and lists the repo under its name again (#44)."""
        feeds = "Market data feeds API for stocks and crypto"
        entry = {"x/risk": {"category": "Risk Modeling", "id": 9}}
        curated = rest_repo(9, "x/risk", stars=300, description=self.ARB_DESC)
        engine = gql_node(5, "z/engine", stars=500)
        data = {"Risk Modeling": [saved_record("a/n2", id=9, stars=300, stargazers_count=300,
                                               description=self.ARB_DESC)],
                "Data and Feeds": [saved_record("a/n2", id=7, stars=400, stargazers_count=400, description=feeds)],
                "Backtesting": [saved_record("z/engine", id=5, stars=500, stargazers_count=500)]}
        with mock.patch.object(ur.requests, "get", FakeRestById({})), contextlib.redirect_stderr(io.StringIO()):
            first, _ = self.run_collect(data, entry, [], self.TOKEN_HEADERS,
                                        {"a/n2": "ERROR", "x/risk": "ERROR", "z/engine": engine},
                                        rest={"x/risk": curated})
            ur.save_data(first)
        saved = json.loads(ur.DATA_PATH.read_text(encoding="utf-8"))
        candidates = json.loads(ur.CANDIDATES_JSON_PATH.read_text(encoding="utf-8"))
        self.assertEqual([(c["full_name"], c["id"], c.get("saved_under_taken_name")) for c in candidates],
                         [("a/n2", 7, True)])
        for case, headers, table in (
            ("the lookup of a/n2 fails again", self.TOKEN_HEADERS,
             {"a/n2": "ERROR", "x/risk": gql_node(9, "x/risk", stars=300, description=self.ARB_DESC),
              "z/engine": engine}),
            ("no token", {}, {}),
        ):
            with self.subTest(case):
                by_id = FakeRestById({7: rest_repo(7, "a/n2", stars=400, description=feeds)})
                with mock.patch.object(ur.requests, "get", by_id), contextlib.redirect_stderr(io.StringIO()):
                    second, _ = self.run_collect(json.loads(json.dumps(saved)), entry, [], headers, table,
                                                 rest={"x/risk": curated}, candidates=[dict(c) for c in candidates])
                self.assertEqual(by_id.ids, [7])
                rows = [(cat, r["full_name"], r.get("saved_under_taken_name")) for cat, repos in second.items()
                        for r in repos if r["id"] == 7]
                self.assertEqual([(name, mark) for _, name, mark in rows], [("a/n2", None)])
                self.assertNotIn(rows[0][0], ur.INTERNAL_CATEGORIES)

    def test_a_record_kept_under_a_renamed_entrys_name_is_kept_on_a_run_that_cant_look_the_name_up(self):
        """An entry can be renamed to its repo's new name, under which another repo's record is kept for the next run's
        lookup. A run that can't look the name up, or has no token, and whose lookup of the record's repo by its id
        fails, keeps that record again rather than drop it as a record under the entry's name, and the next run that
        can look it up finds its repo by its id (#44)."""
        opt = "Options pricing library with Black-Scholes, implied volatility and Greeks"
        mine = gql_node(1, "a/new", stars=300, description=self.ARB_DESC)
        mine_rest = rest_repo(1, "a/new", stars=300, description=self.ARB_DESC)
        engine = gql_node(5, "z/engine", stars=500)
        data = {"Derivatives & Options Pricing": [saved_record("a/new", id=9, stars=400, stargazers_count=400,
                                                               description=opt)],
                "Backtesting": [saved_record("z/engine", id=5, stars=500, stargazers_count=500)]}
        with mock.patch.object(ur.requests, "get", FakeRestById({9: 500})), contextlib.redirect_stderr(io.StringIO()):
            first, _ = self.run_collect(data, {"a/old": {"category": "Risk Modeling", "id": 1}}, [], self.TOKEN_HEADERS,
                                        {"a/old": mine, "a/new": mine, "z/engine": engine},
                                        rest={"a/old": mine_rest, "a/new": mine_rest})
            ur.save_data(first)
        saved = json.loads(ur.DATA_PATH.read_text(encoding="utf-8"))
        candidates = json.loads(ur.CANDIDATES_JSON_PATH.read_text(encoding="utf-8"))
        self.assertEqual([(c["full_name"], c["id"], c.get("saved_under_taken_name")) for c in candidates],
                         [("a/new", 9, True)])
        entry = {"a/new": {"category": "Risk Modeling", "id": 1}}  # renamed, as the run's warning asks
        for case, headers, table in (
            ("the lookup of a/new fails", self.TOKEN_HEADERS, {"a/new": "ERROR", "z/engine": engine}),
            ("no token", {}, {}),
        ):
            with self.subTest(case):
                with mock.patch.object(ur.requests, "get", FakeRestById({9: 500})), \
                        contextlib.redirect_stderr(io.StringIO()):
                    second, _ = self.run_collect(saved, entry, [], headers, table, rest={"a/new": None},
                                                 candidates=candidates)
                    ur.save_data(second)
                self.assertEqual(sorted((cat, r["full_name"], r["id"]) for cat, repos in second.items() for r in repos
                                        if r["id"] in (1, 9)),
                                 [("Candidates to Review", "a/new", 9), ("Risk Modeling", "a/new", 1)])
                saved2 = json.loads(ur.DATA_PATH.read_text(encoding="utf-8"))
                candidates2 = json.loads(ur.CANDIDATES_JSON_PATH.read_text(encoding="utf-8"))
                self.assertEqual([(c["full_name"], c["id"], c.get("saved_under_taken_name")) for c in candidates2],
                                 [("a/new", 9, True)])
                self.assertEqual(wrong_curated_ids({"a/new": 1}, ur.load_saved_records(ur.DATA_PATH)
                                                   + ur.load_saved_records(ur.CANDIDATES_JSON_PATH)), {})
                # Run 3 loads what run 2 saved, and every lookup works.
                by_id = FakeRestById({9: rest_repo(9, "x/moved", stars=400, description=opt)})
                with mock.patch.object(ur.requests, "get", by_id), contextlib.redirect_stderr(io.StringIO()):
                    third, _ = self.run_collect(saved2, entry, [], self.TOKEN_HEADERS,
                                                {"a/new": mine, "z/engine": engine}, rest={"a/new": mine_rest},
                                                candidates=candidates2)
                self.assertEqual(sorted((cat, r["full_name"], r["id"]) for cat, repos in third.items() for r in repos
                                        if r["id"] in (1, 9)),
                                 [("Derivatives & Options Pricing", "x/moved", 9), ("Risk Modeling", "a/new", 1)])
                self.assertEqual(by_id.ids, [9])

    def test_the_repo_under_a_name_the_curated_pass_releases_is_listed_and_saved(self):
        """A curated repo's record without stars, saved under a name the repo has since left, curates the name by its id
        on a run that can't refresh it, and the saved record of the repo that has the name now is left out for that.
        When the curated pass's lookup of the name finds that repo, the claim is released and the repo is listed by its
        own merits, as a search result is, so it's saved for the next run. The curated repo is looked up by its id then,
        and listed in its section under its new name (#44)."""
        curated = {"a/old": {"category": "Backtesting", "id": 1}}
        data = {"Backtesting": [saved_record("owner/engine", id=8),
                                saved_record("a/mid", id=1, stars=0, stargazers_count=0)],
                "Statistical Arbitrage": [saved_record("a/mid", id=7, stars=500, stargazers_count=500,
                                                       description=self.ARB_DESC)]}
        rest = {"a/old": None, "a/mid": rest_repo(7, "a/mid", stars=500, description=self.ARB_DESC)}
        good_table = {"a/old": "ERROR", "a/mid": gql_node(7, "a/mid", stars=500, description=self.ARB_DESC),
                      "owner/engine": gql_node(8, "owner/engine"), "a/new": gql_node(1, "a/new")}
        expected = [("Backtesting", "a/new", 1), ("Backtesting", "owner/engine", 8),
                    ("Statistical Arbitrage", "a/mid", 7)]
        for case, headers, table in (
            ("no token", {}, {}),
            ("the refresh's lookups fail", self.TOKEN_HEADERS,
             {"a/old": "ERROR", "a/mid": "ERROR", "owner/engine": gql_node(8, "owner/engine")}),
        ):
            by_id = FakeRestById({1: rest_repo(1, "a/new")})
            with self.subTest(case):
                with mock.patch.object(ur.requests, "get", by_id), contextlib.redirect_stderr(io.StringIO()) as log:
                    first, _ = self.run_collect(data, curated, [], headers, table, rest=rest)
                    ur.save_data(first)
                    saved = json.loads(ur.DATA_PATH.read_text(encoding="utf-8"))
                    # Run 2 loads what run 1 saved, with the refresh's lookups working.
                    second, _ = self.run_collect(saved, curated, [], self.TOKEN_HEADERS, good_table, rest=rest)
                self.assertIn("stale record: a/mid is repo id 7 now, not 1", log.getvalue())
                self.assertEqual(by_id.ids, [1])
                for final in (first, second):
                    self.assertEqual(sorted((cat, r["full_name"], r["id"]) for cat, repos in final.items()
                                            for r in repos), expected)

    def test_an_entrys_name_the_refresh_followed_by_its_id_isnt_looked_up_again(self):
        """A curated repo can be renamed while another repo renames itself to the name the curated repo left, its
        entry's. The refresh follows the entry's name to the curated repo by its curated id, and warns that the entry
        has the repo's old name. The curated pass doesn't look the name up again, to find the other repo and warn that
        the entry should be updated or removed: the curated repo is listed in its section (#44)."""
        curated = {"a/old": {"category": "Risk Modeling", "id": 1}}
        table = {"a/old": gql_node(7, "a/old", stars=300), "x/y": gql_node(7, "a/old", stars=300),
                 "a/new": gql_node(1, "a/new", description=self.ARB_DESC)}
        taker = saved_record("x/y", id=7, stars=300, stargazers_count=300)
        mine = rest_repo(1, "a/new", description=self.ARB_DESC)
        for case, data, rest in (
            ("the curated repo is saved",
             {"Risk Modeling": [saved_record("a/old", id=1, description=self.ARB_DESC)], "Backtesting": [taker]}, {}),
            # The curated pass looks the curated repo up under its new name, which the rename loop curates.
            ("the curated repo isn't saved", {"Backtesting": [taker]}, {"a/new": mine}),
        ):
            by_id = FakeRestById({1: mine})
            with self.subTest(case):
                with mock.patch.object(ur.requests, "get", by_id), contextlib.redirect_stderr(io.StringIO()) as log:
                    # Any other REST lookup by name, a/old's above all, fails the test.
                    final, _ = self.run_collect(data, curated, [], self.TOKEN_HEADERS, table, rest=rest)
                self.assertEqual([(cat, r["full_name"], r["id"]) for cat, repos in final.items() for r in repos],
                                 [("Risk Modeling", "a/new", 1)])
                self.assertEqual(by_id.ids, [1])
                warnings = [line for line in log.getvalue().splitlines() if line.startswith("::warning::")]
                self.assertEqual(warnings, [
                    "::warning::Curated name a/old now belongs to repo id 7, not its curated id 1, so the entry "
                    "follows repo 1, now named a/new. If that's the curated repo, update the entry's name in "
                    "data/curated_mappings.json; if not, correct its id there."])

    def test_a_curated_repo_held_back_under_a_taken_name_is_looked_up_by_its_id_again(self):
        """The refresh can find another repo under a curated repo's saved name and fail to look the curated repo up by
        its id. Its record isn't listed while the run may find the repo. If nothing has listed it once the curated
        pass's lookup of the curated name finds the other repo, or fails, the run looks the curated repo up by its id
        again. Found, it's listed in its section under its new name. With no repo under its id (a 404), it isn't, and
        the run warns that the entry needs updating or removing. If this lookup fails too, the saved record is listed,
        as before the refresh could tell, with a warning that its link opens another repo: so a cornerstone renamed
        upstream isn't missing from the README, which would stop the day's update (#44, #96)."""
        curated = {"foo/bar": {"category": "Risk Modeling", "id": 1}}
        other = gql_node(2, "foo/bar", description="Another repo, created under the old name")
        data = {"Risk Modeling": [saved_record("foo/bar", id=1, description=self.ARB_DESC)],
                "Backtesting": [saved_record("owner/engine", id=5)]}
        table = {"foo/bar": other, "owner/engine": gql_node(5, "owner/engine")}
        # GitHub has no description for it, so the saved one is kept, as the refresh keeps it.
        moved = rest_repo(1, "foo/bar-legacy", description=None)
        for (pass_case, answer, holder), (lookup, second, listed, outcome) in itertools.product(
            (("the curated pass finds the other repo", gm.graphql_repo_to_record(other), "repo id 2"),
             ("the curated pass's lookup fails", None, "another repo")),
            (("finds the repo", moved, [("Risk Modeling", "foo/bar-legacy", 1)],
              "not its curated id 1, so the entry for foo/bar follows repo 1, now named foo/bar-legacy. If that's "
              "the curated repo, update the entry's name in data/curated_mappings.json; if not, correct its id there."),
             ("answers 404", 404, [],
              "and GitHub has no repo with the curated id 1 any more, so the curated repo isn't listed. Update or "
              "remove the entry for foo/bar in data/curated_mappings.json."),
             ("fails", 500, [("Risk Modeling", "foo/bar", 1)],
              "and the lookup of the curated repo by its id, 1, failed, so its saved record is listed, with a link "
              "that opens another repo, until a run finds it. If it was renamed, update the entry for foo/bar in "
              "data/curated_mappings.json.")),
        ):
            by_id = FakeRestById({1: (500, second)})
            with self.subTest(pass_case, second_lookup=lookup):
                with mock.patch.object(ur.requests, "get", by_id), contextlib.redirect_stderr(io.StringIO()) as log:
                    final, _ = self.run_collect(data, curated, [], self.TOKEN_HEADERS, table, rest={"foo/bar": answer})
                    ur.save_data(final)
                saved = ur.load_saved_records(ur.DATA_PATH)
                self.assertEqual(sorted((cat, r["full_name"], r["id"]) for cat, repos in final.items() for r in repos),
                                 sorted(listed + [("Backtesting", "owner/engine", 5)]))
                self.assertEqual([r["description"] for r in final["Risk Modeling"]], [self.ARB_DESC] * len(listed))
                self.assertEqual(by_id.ids, [1, 1])
                warnings = [line for line in log.getvalue().splitlines() if line.startswith("::warning::Curated name")]
                self.assertEqual(warnings, [f"::warning::Curated name foo/bar now belongs to {holder}, {outcome}"])
                # The daily job's cornerstone check finds it, unless GitHub has no repo with its id.
                self.assertEqual(missing_cornerstones(["foo/bar"], ur.generate_readme(final), {"foo/bar": 1}, saved),
                                 [] if listed else ["foo/bar"])

    def test_a_held_back_curated_repo_the_run_lists_by_its_id_isnt_looked_up_again(self):
        """A held-back curated repo that the run lists by its id, here a search that finds it under its new name, isn't
        looked up by its id again, whether the curated pass's lookup of the curated name finds the other repo or
        fails: it's listed, and its saved record, whose link opens the other repo, isn't (#44)."""
        other = gql_node(2, "foo/bar", description="Another repo, created under the old name")
        data = {"Risk Modeling": [saved_record("foo/bar", id=1, description=self.ARB_DESC)],
                "Backtesting": [saved_record("owner/engine", id=5)]}
        table = {"foo/bar": other, "owner/engine": gql_node(5, "owner/engine")}
        found = rest_repo(1, "foo/bar-legacy", description=self.ARB_DESC)
        keys = {"GITHUB_TOKEN": "test-token", "SERPAPI_KEY": None}
        for case, answer in (("finds the other repo", gm.graphql_repo_to_record(other)), ("fails", None)):
            by_id = FakeRestById({1: 500})
            with self.subTest(curated_pass=case):
                with (
                    mock.patch.object(ur, "get_api_key", keys.get),
                    mock.patch.object(ur, "search_repositories", lambda query, headers: [dict(found)]),
                    mock.patch.object(ur, "fetch_readme_text", lambda owner, repo, headers: ""),
                    mock.patch.object(ur, "fetch_huggingface_search", lambda query, is_dataset=False: []),
                    mock.patch.object(ur.requests, "get", by_id),
                    contextlib.redirect_stderr(io.StringIO()) as log,
                ):
                    final, _ = self.run_collect(data, {"foo/bar": {"category": "Risk Modeling", "id": 1}}, [],
                                                self.TOKEN_HEADERS, table, rest={"foo/bar": answer},
                                                skip_search=False)
                self.assertEqual(sorted((cat, r["full_name"], r["id"]) for cat, repos in final.items() for r in repos),
                                 [("Backtesting", "owner/engine", 5), ("Risk Modeling", "foo/bar-legacy", 1)])
                self.assertEqual(by_id.ids, [1])  # the refresh's lookup
                self.assertNotIn("its saved record is listed", log.getvalue())
                self.assertNotIn("follows repo 1", log.getvalue())

    def test_a_held_back_record_isnt_listed_under_a_name_another_listed_record_has(self):
        """When the run's lookup of a held-back curated repo by its id fails, its saved record isn't listed under a name
        or a link another record listed this run has: that record is the repo that has the name now. Here the refresh
        finds that from another record it updates, so it doesn't look the curated repo up by its id itself. The other
        repo can be curated too, so the run curates the name for it: the warnings name the curated repo's saved name as
        that, not as a curated name, and don't ask for the entry's id to be corrected (#44)."""
        data = {"Backtesting": [saved_record("z/seven", id=7, stars=500, stargazers_count=500)],
                "Risk Modeling": [saved_record("a/mid", id=1, stars=400, stargazers_count=400,
                                               description=self.ARB_DESC)]}
        table = {"a/old": "ERROR", "a/mid": "ERROR", "z/seven": gql_node(7, "a/mid", stars=500)}
        entry = {"a/old": {"category": "Risk Modeling", "id": 1}}
        subject = "a/mid, the name the curated repo for a/old was saved under, now belongs to another repo"
        for (case, curated), (lookup, answer, listed, line) in itertools.product(
            (("the other repo isn't curated", entry),
             ("the other repo is curated", dict(entry, **{"z/seven": {"category": "Backtesting", "id": 7}}))),
            (("fails", 500, [], f"::warning::{subject}, and the lookup of the curated repo by its id, 1, failed, so it "
              "isn't listed. If it was renamed, update the entry for a/old in data/curated_mappings.json."),
             ("finds the repo", rest_repo(1, "a/new", stars=400, description=self.ARB_DESC),
              [("Risk Modeling", "a/new", 1)], "  a/mid is another repo's now: repo 1, curated as a/old, is now named "
              "a/new")),
        ):
            by_id = FakeRestById({1: answer})
            with self.subTest(case, lookup_by_id=lookup):
                with mock.patch.object(ur.requests, "get", by_id), contextlib.redirect_stderr(io.StringIO()) as log:
                    final, _ = self.run_collect(data, curated, [], self.TOKEN_HEADERS, table, rest={"a/old": None})
                self.assertEqual(sorted((cat, r["full_name"], r["id"]) for cat, repos in final.items() for r in repos),
                                 sorted(listed + [("Backtesting", "a/mid", 7)]))
                self.assertEqual(by_id.ids, [1])
                self.assertIn(line, log.getvalue())
                self.assertNotIn("Curated name a/mid", log.getvalue())

    def test_a_held_back_record_is_listed_though_a_model_or_a_candidate_has_its_name(self):
        """When the run's lookup of a held-back curated repo by its id fails, its saved record is listed, with a
        warning, though something other than a GitHub repo the README lists has its name: a Hugging Face model, or the
        repo that has the name now, when it's in Candidates to Review. So a cornerstone renamed upstream isn't missing
        from the README, which would stop the day's update (#44, #96)."""
        engine = saved_record("owner/engine", id=5)
        model = {"full_name": "a/mid", "type": "huggingface", "source": "huggingface", "stars": 50,
                 "html_url": "https://huggingface.co/a/mid", "description": "A financial time series model",
                 "stargazers_count": 50, "downloads": 9000, "pushed_at": RECENT_PUSH}
        unsorted = "Systematic Trading in python"  # no section's
        holder = gql_node(7, "a/mid", stars=400, description=unsorted)
        base = {"a/old": "ERROR", "owner/engine": gql_node(5, "owner/engine")}
        for case, more, candidates, table, rows in (
            ("a Hugging Face model", {"AI Models & Datasets": [model]}, [],
             {"a/mid": gql_node(2, "a/mid", description="Another repo, created under the old name")},
             [("AI Models & Datasets", "a/mid", None)]),
            ("a repo in Candidates to Review", {},
             [saved_record("c/seven", id=7, stars=400, stargazers_count=400, description=unsorted)],
             {"a/mid": "ERROR", "c/seven": holder}, [("Candidates to Review", "a/mid", 7)]),
        ):
            with (
                self.subTest(case),
                mock.patch.object(ur.requests, "get", FakeRestById({1: 500})),
                mock.patch.object(ur, "refresh_huggingface_records", lambda records: None),
                mock.patch.object(ur, "describe_huggingface_entries", lambda grouped: None),
                contextlib.redirect_stderr(io.StringIO()) as log,
            ):
                data = {"Risk Modeling": [saved_record("a/mid", id=1, description=self.ARB_DESC)],
                        "Backtesting": [engine], **more}
                final, _ = self.run_collect(data, {"a/old": {"category": "Risk Modeling", "id": 1}}, [],
                                            self.TOKEN_HEADERS, dict(base, **table), rest={"a/old": None},
                                            candidates=candidates)
                ur.save_data(final)
                self.assertEqual(sorted((cat, r["full_name"], r.get("id")) for cat, repos in final.items()
                                        for r in repos),
                                 sorted(rows + [("Backtesting", "owner/engine", 5), ("Risk Modeling", "a/mid", 1)]))
                self.assertEqual(log.getvalue().count("failed, so its saved record is listed, with a link that opens "
                                                      "another repo, until a run finds it."), 1)
                self.assertEqual(missing_cornerstones(["a/old"], ur.generate_readme(final), {"a/old": 1},
                                                      ur.load_saved_records(ur.DATA_PATH)), [])

    def test_a_deleted_curated_repos_saved_record_isnt_listed_when_its_own_lookup_fails(self):
        """The refresh can find that GitHub has no repo with a curated repo's id, while its lookup of the name the
        repo's record is saved under fails. The record isn't listed, or saved, however many stars it has: its link
        opens nothing. The run warns that the entry needs updating or removing if another repo has its name (#44)."""
        entry = {"a/old": {"category": "Risk Modeling", "id": 1}}
        for (case, node, answer, ids), stars in itertools.product(
            (("no repo has the entry's name", None, None, [1]),
             ("another repo has the entry's name", gql_node(2, "a/old"), rest_repo(2, "a/old"), [1, 1])), (15, 400),
        ):
            by_id = FakeRestById({1: 404})
            with self.subTest(case, stars=stars):
                listed, _, log = self.collect_with_discovery(
                    {"Risk Modeling": [saved_record("a/new", id=1, stars=stars, stargazers_count=stars,
                                                    description=self.ARB_DESC)],
                     "Backtesting": [saved_record("owner/engine", id=5)]},
                    entry, {"a/old": node, "a/new": "ERROR", "owner/engine": gql_node(5, "owner/engine")},
                    {"a/old": answer}, by_id=by_id, save=True)
                self.assertEqual(listed, [("Backtesting", "owner/engine", 5)])
                self.assertEqual([r["id"] for r in ur.load_saved_records(ur.DATA_PATH)
                                  + ur.load_saved_records(ur.CANDIDATES_JSON_PATH)], [5])
                self.assertEqual(by_id.ids, ids)
                self.assertEqual("::warning::Curated name a/old now belongs to repo id 2, and GitHub has no repo with "
                                 "the curated id 1 any more, so the curated repo isn't listed. Update or remove the "
                                 "entry for a/old in data/curated_mappings.json." in log, answer is not None)

    def test_a_held_back_record_doesnt_keep_out_a_curated_repo_renamed_to_its_name(self):
        """A held-back curated repo's lookup by id can fail again while the curated pass is still to look up another
        curated repo, one that renamed itself to the name the record was saved under. The record isn't listed: that
        name is the other repo's, which is listed there, whether the curated pass or the refresh follows the rename.
        The refresh's answer lists it when the curated pass's lookup of it fails, and the record isn't listed then
        either (#44)."""
        curated = {"b/old": {"category": "Execution and HFT", "id": 2},
                   "a/old": {"category": "Risk Modeling", "id": 1}}
        # Repo 2 was a/mid. Repo 1 renamed itself to a/mid, and repo 7 took b/old.
        data = {"Execution and HFT": [saved_record("a/mid", id=2, description="Order execution and HFT engine")],
                "Backtesting": [saved_record("owner/engine", id=5)]}
        renamed = gql_node(1, "a/mid", description=self.ARB_DESC)
        taker = rest_repo(7, "b/old", description="Another repo, created under the old name")
        engine = [("Backtesting", "owner/engine", 5)]
        for case, old_node, rest, listed in (
            # The rename loop curates a/mid, which the curated pass then looks up.
            ("the refresh follows the rename", renamed, {"b/old": taker, "a/mid": rest_repo(1, "a/mid")},
             engine + [("Risk Modeling", "a/mid", 1)]),
            # The curated pass's lookup of a/old finds the repo under a/mid, after b/old's.
            ("the curated pass follows it", "ERROR", {"b/old": taker, "a/old": rest_repo(1, "a/mid")},
             engine + [("Risk Modeling", "a/mid", 1)]),
            ("the curated pass's lookup of a/mid fails", renamed, {"b/old": taker, "a/mid": None},
             engine + [("Risk Modeling", "a/mid", 1)]),
        ):
            table = {"a/old": old_node, "a/mid": renamed, "b/old": gql_node(7, "b/old"),
                     "owner/engine": gql_node(5, "owner/engine")}
            by_id = FakeRestById({2: 500})
            with self.subTest(case):
                with mock.patch.object(ur.requests, "get", by_id), contextlib.redirect_stderr(io.StringIO()) as log:
                    final, _ = self.run_collect(data, curated, [], self.TOKEN_HEADERS, table, rest=rest)
                self.assertEqual(sorted((cat, r["full_name"], r["id"]) for cat, repos in final.items() for r in repos),
                                 listed)
                self.assertEqual(by_id.ids, [2, 2, 2])  # the refresh's, for b/old and for a/mid, and the curated pass's
                warnings = [line for line in log.getvalue().splitlines() if line.startswith("::warning::Curated name")]
                self.assertEqual(warnings, [
                    "::warning::Curated name b/old now belongs to repo id 7, and the lookup of the curated repo by its "
                    "id, 2, failed, so it isn't listed. If it was renamed, update the entry for b/old in "
                    "data/curated_mappings.json."])

    def test_a_held_back_curated_repo_found_by_its_id_is_curated_under_its_new_name(self):
        """A held-back curated repo that the run finds by its id is curated under its new name, with its id. So it's
        listed in its section though it fails a check the curated treatment skips (here 15 stars, or archived), and
        another repo's stale record under that name, in another section, isn't listed in its place: it's kept in
        Candidates to Review for the next run's lookup (#44)."""
        curated = {"foo/bar": {"category": "Risk Modeling", "id": 1}}
        other = gql_node(2, "foo/bar", description="Another repo, created under the old name")
        data = {"Risk Modeling": [saved_record("foo/bar", id=1, description=self.ARB_DESC)],
                "Backtesting": [saved_record("owner/engine", id=5)]}
        table = {"foo/bar": other, "owner/engine": gql_node(5, "owner/engine"), "foo/bar-legacy": "ERROR"}
        moved = rest_repo(1, "foo/bar-legacy", description=self.ARB_DESC)
        stale = saved_record("foo/bar-legacy", id=7, stars=400, stargazers_count=400)  # Backtesting by its description
        for case, found, saved, kept in (
            ("it has 15 stars", dict(moved, stargazers_count=15, watchers_count=15), [], []),
            ("it's archived", dict(moved, archived=True), [], []),
            ("another repo's stale record is under its new name", moved, [stale],
             [("Candidates to Review", "foo/bar-legacy", 7)]),
        ):
            by_id = FakeRestById({1: (500, found)})
            with self.subTest(case):
                with mock.patch.object(ur.requests, "get", by_id), contextlib.redirect_stderr(io.StringIO()) as log:
                    final, _ = self.run_collect(dict(data, Backtesting=data["Backtesting"] + saved), curated, [],
                                                self.TOKEN_HEADERS, table,
                                                rest={"foo/bar": gm.graphql_repo_to_record(other)})
                self.assertEqual(sorted((cat, r["full_name"], r["id"]) for cat, repos in final.items() for r in repos),
                                 sorted(kept + [("Backtesting", "owner/engine", 5),
                                                ("Risk Modeling", "foo/bar-legacy", 1)]))
                self.assertEqual(by_id.ids, [1, 1])
                self.assertNotIn("isn't listed", log.getvalue())
                self.assertEqual(ur.generate_readme(final).count("](https://github.com/foo/bar-legacy)"), 1)

    def test_a_held_back_curated_repo_found_under_a_name_another_curated_repos_stale_record_holds_is_listed(self):
        """A held-back curated repo can be found by its id under a name another curated repo's stale record holds, a
        record the refresh couldn't update, which curates the name by its id. The answer shows the found repo under the
        name, so it releases that claim: the found repo is listed in its section under the name, with no warning that
        the name is curated for another repo, and the other curated repo is held back in turn, to be found under its
        entry's name or by its id (#44)."""
        curated = {"a/old": {"category": "Risk Modeling", "id": 1}, "b/old": {"category": "Backtesting", "id": 2}}
        data = {"Risk Modeling": [saved_record("a/old", id=1, description=self.ARB_DESC)],
                "Backtesting": [saved_record("owner/engine", id=5), saved_record("c/mid", id=2)]}
        table = {"a/old": gql_node(7, "a/old", description="A to-do list app"), "c/mid": "ERROR", "b/old": "ERROR",
                 "owner/engine": gql_node(5, "owner/engine")}
        taker = rest_repo(7, "a/old", description="A to-do list app")
        other = rest_repo(2, "c/new")
        for (a_case, a_answer), (b_case, b_answer, b_ids) in itertools.product(
            (("the curated pass finds the repo that took a/old", taker),
             ("the curated pass's lookup of a/old fails", None)),
            (("finds the other curated repo under b/old", other, []), ("the lookup of b/old fails", None, [2])),
        ):
            by_id = FakeRestById({1: (500, rest_repo(1, "c/mid", description=self.ARB_DESC)), 2: other})
            with self.subTest(a_case, b_old=b_case):
                with mock.patch.object(ur.requests, "get", by_id), contextlib.redirect_stderr(io.StringIO()) as log:
                    final, _ = self.run_collect(data, curated, [], self.TOKEN_HEADERS, table,
                                                rest={"a/old": a_answer, "b/old": b_answer})
                    ur.save_data(final)
                self.assertEqual(sorted((cat, r["full_name"], r["id"]) for cat, repos in final.items() for r in repos),
                                 [("Backtesting", "c/new", 2), ("Backtesting", "owner/engine", 5),
                                  ("Risk Modeling", "c/mid", 1)])
                self.assertEqual(by_id.ids, [1, 1] + b_ids)
                self.assertIn("stale record: c/mid is repo id 1 now, not 2", log.getvalue())
                self.assertNotIn("that name is curated for another repo", log.getvalue())
                self.assertEqual(missing_cornerstones(["a/old", "b/old"], ur.generate_readme(final),
                                                      {"a/old": 1, "b/old": 2}, ur.load_saved_records(ur.DATA_PATH)),
                                 [])

    def test_another_repos_stale_record_where_a_curated_repo_is_listed_is_kept_for_the_next_run(self):
        """An answer of the run can list a curated repo where another repo's stale record is listed in the same section:
        under the name the curated repo has now, which the other repo left. That record isn't listed, as its link opens
        the curated repo, and it isn't lost either: it's kept in Candidates to Review, so it's saved, and the next run
        looks it up by its id and lists it under its new name, even when that run's other lookups of the curated repo
        fail. So whichever answer lists the curated repo: the lookup of a held-back curated repo by its id, a seed
        list's link to an old name of it, or the curated pass's lookup of its entry's name (#44)."""
        curated = {"c/old": {"category": "Backtesting", "id": 1}}
        seed_meta = {"full_name": self.SEED, "html_url": f"https://github.com/{self.SEED}", "id": 3,
                     "description": "A curated list of quant trading resources", "stargazers_count": 900}
        another = "A to-do list app"
        engine = saved_record("owner/engine", id=5)
        stale = saved_record("x/new", id=7, stars=400, stargazers_count=400)  # Backtesting by its description
        mine = rest_repo(1, "x/new")
        for case, data, table, rest, seeds, by_id in (
            ("the run looks the held-back curated repo up by its id",
             [saved_record("c/old", id=1), engine, stale],
             {"c/old": gql_node(9, "c/old", description=another), "x/new": "ERROR",
              "owner/engine": gql_node(5, "owner/engine")},
             {"c/old": rest_repo(9, "c/old", description=another)}, [], {1: (500, mine)}),
            ("a seed list links the curated repo by an old name", [engine, stale],
             {"c/old": "ERROR", "x/new": "ERROR", "x/older": gql_node(1, "x/new"),
              "owner/engine": gql_node(5, "owner/engine")},
             {"c/old": None, self.SEED: seed_meta}, [self.SEED], {}),
            ("the curated pass looks the entry's name up", [engine, stale],
             {"c/old": "ERROR", "x/new": "ERROR", "owner/engine": gql_node(5, "owner/engine")}, {"c/old": mine}, [],
             {}),
        ):
            with self.subTest(case):
                listed, _, _ = self.collect_with_discovery(
                    {"Backtesting": data}, curated, table, rest, seeds=seeds,
                    readme="- [X](https://github.com/x/older)", by_id=by_id, save=True)
                self.assertEqual([row for row in listed if row[2] in (1, 7)],
                                 [("Backtesting", "x/new", 1), ("Candidates to Review", "x/new", 7)])
                saved = json.loads(ur.DATA_PATH.read_text(encoding="utf-8"))
                candidates = json.loads(ur.CANDIDATES_JSON_PATH.read_text(encoding="utf-8"))
                self.assertEqual([(c["full_name"], c["id"]) for c in candidates], [("x/new", 7)])
                # Run 2 finds the other repo by its id, while the curated pass's lookups of the curated repo fail.
                by_id = FakeRestById({1: mine, 7: rest_repo(7, "x/newer", stars=400)})
                table2 = {"c/old": gql_node(9, "c/old", description=another), "x/new": gql_node(1, "x/new"),
                          "owner/engine": gql_node(5, "owner/engine")}
                with mock.patch.object(ur.requests, "get", by_id), contextlib.redirect_stderr(io.StringIO()):
                    second, _ = self.run_collect(saved, curated, [], self.TOKEN_HEADERS, table2,
                                                 rest={"c/old": None, "x/new": None}, candidates=candidates)
                self.assertEqual(sorted((cat, r["full_name"], r["id"]) for cat, repos in second.items()
                                        for r in repos if r["id"] in (1, 7)),
                                 [("Backtesting", "x/new", 1), ("Backtesting", "x/newer", 7)])
                self.assertEqual(by_id.ids, [1, 7])

    def test_another_repos_stale_record_under_a_seed_lists_new_name_is_kept_for_the_next_run(self):
        """A seed list can be renamed to a name another listed repo has left. On a run that can't look the names up,
        the other repo's saved record is listed under the name until the seed pass finds the seed list there: then
        it's kept in Candidates to Review, as when the run's other answers list a repo under a stale record's URL, so
        it's saved, and the next run finds it by its id. Whether or not the seed list is curated (#44)."""
        lists = "A curated list of quant trading resources"
        seed_meta = rest_repo(3, "s/new", stars=900, description=lists)
        other = saved_record("s/new", id=8, stars=500, stargazers_count=500, description=lists)
        for case, curated in (("an uncurated seed list", {}),
                              ("a curated seed list", {"s/old": {"category": "Source Lists", "id": 3}})):
            with self.subTest(case):
                listed, _, _ = self.collect_with_discovery(
                    {"Source Lists": [dict(other)], "Backtesting": [saved_record("owner/engine", id=5)]}, curated,
                    {"s/old": "ERROR", "s/new": "ERROR", "owner/engine": gql_node(5, "owner/engine")},
                    {"s/old": seed_meta}, seeds=["s/old"], save=True)
                self.assertEqual([row for row in listed if row[2] in (3, 8)],
                                 [("Candidates to Review", "s/new", 8), ("Source Lists", "s/new", 3)])
                saved = json.loads(ur.DATA_PATH.read_text(encoding="utf-8"))
                candidates = json.loads(ur.CANDIDATES_JSON_PATH.read_text(encoding="utf-8"))
                self.assertEqual([(c["full_name"], c["id"], c.get("saved_under_taken_name")) for c in candidates],
                                 [("s/new", 8, True)])
                # Run 2 loads what run 1 saved, and every lookup works.
                by_id = FakeRestById({8: rest_repo(8, "s/newer", stars=500, description=lists)})
                now = gql_node(3, "s/new", stars=900, description=lists)
                with mock.patch.object(ur.requests, "get", by_id), contextlib.redirect_stderr(io.StringIO()):
                    table2 = {"s/old": now, "s/new": now, "owner/engine": gql_node(5, "owner/engine")}
                    second, _ = self.run_collect(saved, curated, [], self.TOKEN_HEADERS, table2,
                                                 rest={"s/old": seed_meta}, candidates=candidates)
                self.assertEqual(sorted((cat, r["full_name"], r["id"]) for cat, repos in second.items() for r in repos
                                        if r["id"] in (3, 8)),
                                 [("Source Lists", "s/new", 3), ("Source Lists", "s/newer", 8)])
                self.assertEqual(by_id.ids, [8])

    def test_the_curated_repos_whose_claims_one_answer_releases_are_looked_up_in_a_fixed_order(self):
        """One answer of the run can release the claims of two curated repos' stale records: here a seed list links
        a/old, which GitHub answers with another repo, now named a/new. Both curated repos are looked up by their ids
        in the same order on every run, the one whose record has the answer's name first, and the warnings and the
        records they list follow it. Not the order of a set of the names, which changes with Python's hash seed, and
        with it the order of tied records in the files the daily job commits (#44)."""
        curated = {"e/one": {"category": "Backtesting", "id": 1}, "e/two": {"category": "Backtesting", "id": 2}}
        data = {"Risk Modeling": [saved_record("a/old", id=1, description=self.ARB_DESC)],
                "Backtesting": [saved_record("a/new", id=2), saved_record("owner/engine", id=5)]}
        table = {"a/old": ("ERROR", gql_node(33, "a/new", stars=5, description="A to-do list app")),
                 "a/new": "ERROR", "owner/engine": gql_node(5, "owner/engine"), "e/one": "ERROR", "e/two": "ERROR"}
        seed_meta = {"full_name": self.SEED, "html_url": f"https://github.com/{self.SEED}", "id": 3,
                     "description": "A curated list of quant trading resources", "stargazers_count": 900}
        rest = {self.SEED: seed_meta, "e/one": None, "e/two": None}
        for case, by_id, names in (
            ("both lookups by id fail", {1: 500, 2: 500}, ["a/new", "a/old"]),
            ("both lookups by id work", {1: rest_repo(1, "x/one", stars=50), 2: rest_repo(2, "x/two", stars=50)},
             ["x/two", "x/one"]),
        ):
            with self.subTest(case):
                lookups = FakeRestById(by_id)
                _, _, log = self.collect_with_discovery(data, curated, table, rest, seeds=[self.SEED],
                                                        readme="- [X](https://github.com/a/old)", by_id=lookups,
                                                        save=True)
                self.assertEqual(lookups.ids, [2, 1])
                saved = json.loads(ur.DATA_PATH.read_text(encoding="utf-8"))
                self.assertEqual([r["full_name"] for r in saved["Backtesting"] if r["id"] in (1, 2)], names)
                warnings = [line for line in log.splitlines() if "lookup of the curated repo by its id" in line]
                self.assertEqual([re.search(r"by its id, (\d+),", line).group(1) for line in warnings],
                                 ["2", "1"] if case.endswith("fail") else [])

    def test_a_held_back_curated_repo_the_curated_pass_lists_after_its_lookup_by_id_fails_isnt_listed_twice(self):
        """The curated pass can list a held-back curated repo after the run's lookup of it by its id failed: here its
        lookup of another curated repo's stale name finds it. Its saved record, whose link opens another repo, isn't
        listed then, and the warning says where the repo is listed (#44)."""
        curated = {"x/old": {"category": "Risk Modeling", "id": 1}, "y/old": {"category": "Backtesting", "id": 2}}
        data = {"Risk Modeling": [saved_record("x/old", id=1, stars=300, stargazers_count=300,
                                               description=self.ARB_DESC)],
                "Backtesting": [saved_record("p/name", id=2, stars=0, stargazers_count=0),
                                saved_record("owner/engine", id=5)]}
        table = {"x/old": gql_node(8, "x/old", description="A to-do list app"), "p/name": "ERROR", "y/old": "ERROR",
                 "owner/engine": gql_node(5, "owner/engine")}
        rest = {"x/old": rest_repo(8, "x/old", description="A to-do list app"), "y/old": None,
                "p/name": rest_repo(1, "p/name", stars=300, description=self.ARB_DESC)}
        by_id = FakeRestById({1: 500, 2: rest_repo(2, "y/now")})
        with mock.patch.object(ur.requests, "get", by_id), contextlib.redirect_stderr(io.StringIO()) as log:
            final, _ = self.run_collect(data, curated, [], self.TOKEN_HEADERS, table, rest=rest)
        self.assertEqual(sorted((cat, r["full_name"], r["id"]) for cat, repos in final.items() for r in repos),
                         [("Backtesting", "owner/engine", 5), ("Backtesting", "y/now", 2),
                          ("Risk Modeling", "p/name", 1)])
        self.assertEqual(by_id.ids, [1, 1, 2])
        warnings = [line for line in log.getvalue().splitlines() if line.startswith("::warning::Curated name x/old")]
        self.assertEqual(warnings, [
            "::warning::Curated name x/old now belongs to repo id 8, and the curated repo for x/old, repo 1, is listed "
            "as p/name. If that's its new name, update the entry in data/curated_mappings.json."])

    def test_a_curated_repo_under_a_name_another_record_claimed_keeps_its_place_in_a_full_section(self):
        """A seed list's link can find a curated repo under a new name that another repo's saved record claims, on a run
        that can't look that repo up, so the run can't curate the name for the curated repo. The curated repo is filed
        in its entry's section by its id, and pinned there by its id too, so a full section doesn't cut it; the
        weakest other repo gives way. The other record stays listed (#44)."""
        risk = "Value at risk and portfolio risk modeling library"
        names = [f"big/risk{i}" for i in range(ur.CATEGORY_LIMIT)]
        table = {name: gql_node(300 + i, name, stars=5000 + i, description=risk) for i, name in enumerate(names)}
        moved = gql_node(1, "a/new", stars=400, description=self.ARB_DESC)
        table.update({"a/old": "ERROR", "a/new": moved, "a/older": moved})
        data = {"Backtesting": [saved_record("a/new", id=9, stars=30, stargazers_count=30)],
                "Risk Modeling": [saved_record(name, id=300 + i, description=risk) for i, name in enumerate(names)]}
        seed_meta = {"full_name": self.SEED, "html_url": f"https://github.com/{self.SEED}", "id": 3,
                     "description": "A curated list of quant trading resources", "stargazers_count": 900}
        listed, _, _ = self.collect_with_discovery(
            data, {"a/old": {"category": "Risk Modeling", "id": 1}}, table, {"a/old": None, self.SEED: seed_meta},
            seeds=[self.SEED], readme="- [Arbkit](https://github.com/a/older)", by_id={9: 500})
        self.assertEqual([row for row in listed if row[0] == "Risk Modeling"],
                         sorted([("Risk Modeling", "a/new", 1)]
                                + [("Risk Modeling", name, 300 + i) for i, name in enumerate(names) if i > 0]))
        self.assertIn(("Backtesting", "a/new", 9), listed)

    def test_collect_keeps_pinned_repos_in_full_sections(self):
        """A seed list, and a repo curated under its old name, keep their places in full sections (#30)."""
        limit, list_desc = ur.CATEGORY_LIMIT, "A curated list of quant trading resources"
        engines = [f"big/engine{i}" for i in range(limit)]
        lists = [f"big/awesome-quant{i}" for i in range(ur.LONGER_CATEGORIES["Source Lists"])]
        table = {name: gql_node(100 + i, name, stars=5000 + i) for i, name in enumerate(engines)}
        for i, name in enumerate(lists):
            table[name] = gql_node(200 + i, name, stars=5000 + i, description=list_desc)
        table["old-owner/small-engine"] = gql_node(1, "New-Owner/Small-Engine", stars=60)
        table["seed/awesome-small"] = gql_node(2, "Seed/Awesome-Small", stars=40, description=list_desc)
        data = {
            "Backtesting": [saved_record(name) for name in engines + ["Old-Owner/Small-Engine"]],
            "Source Lists": [saved_record(name, description=list_desc) for name in lists + ["Seed/Awesome-Small"]],
        }
        final, _ = self.run_collect(
            data,
            curated={"Old-Owner/Small-Engine": {"category": "Backtesting"}},
            seeds=["https://github.com/Seed/Awesome-Small"],
            headers=self.TOKEN_HEADERS,
            table=table,
        )
        # Each section keeps its pinned repo, last by score, and drops its weakest other repo.
        self.assertEqual([r["full_name"] for r in final["Backtesting"]],
                         list(reversed(engines[1:])) + ["New-Owner/Small-Engine"])
        self.assertEqual([r["full_name"] for r in final["Source Lists"]],
                         list(reversed(lists[1:])) + ["Seed/Awesome-Small"])

    SEED = "seed/awesome-quant"

    def run_seed_pass(self, readme, data, table=None, arxiv="", pinned=(), scholar=None, huggingface=None,
                      token=True, search=(), curated=None, by_id=None, rest=None):
        """Run collect_repositories() with discovery on: each search finds the records in `search`, and seed lists
        link what their READMEs do.

        `readme` is the README of the one seed list, SEED, or a dict of each seed list's README by its owner/name,
        "" for one that can't be read. `arxiv` is the feed arXiv's API answers with, and `pinned` the
        arXiv ids in data/pinned_papers.txt. With `scholar`, Google Scholar is searched too: it answers each of
        SCHOLAR_KEYWORDS with scholar[keyword], or with nothing; a name stands for scholar_result(name).
        `huggingface`, a FakeHuggingFace, answers requests to Hugging Face; by default, each one answers 404.
        Without `token`, the run has no GitHub token, so the seed lists aren't read. `curated` is the curated
        mappings, `by_id` answers GitHub's lookups by id (see FakeRestById), and `rest` its lookups by name, over the
        seed lists' own (see run_collect()).
        Returns the final lists, the GraphQL fake, and the URL of every GET request. The run's log is left
        in self.seed_pass_log.
        """
        urls = []
        huggingface = huggingface or FakeHuggingFace()
        readmes = readme if isinstance(readme, dict) else {self.SEED: readme}
        by_id = FakeRestById(by_id or {})

        def get(url, timeout=None, params=None, headers=None):
            urls.append(url)
            if url.startswith(FakeRestById.PREFIX):
                return by_id(url, headers=headers, timeout=timeout)
            if url.startswith("https://huggingface.co/"):
                return huggingface(url, params=params, timeout=timeout)
            if not url.startswith("https://export.arxiv.org/"):
                raise UnexpectedCall(f"unexpected HTTP GET: {url}")
            response = ur.requests.Response()
            response.status_code = 200
            response._content = (arxiv or arxiv_feed()).encode("utf-8")
            return response

        def fetch_readme_text(owner, repo, headers):
            # With the run's token, as the seed pass's other GitHub requests are made (#56).
            self.assertEqual(headers, self.TOKEN_HEADERS)
            return readmes[f"{owner}/{repo}"]

        def seed_meta(name):
            return {"full_name": name, "html_url": f"https://github.com/{name}", "default_branch": "main",
                    "description": "A curated list of quant trading resources", "stargazers_count": 900}
        keys = {"GITHUB_TOKEN": "test-token" if token else None, "SERPAPI_KEY": "test-serpapi-key" if scholar else None}
        with (
            mock.patch.object(ur, "get_api_key", keys.get),
            mock.patch.object(ur, "search_repositories", lambda query, headers: [dict(repo) for repo in search]),
            mock.patch.object(ur, "fetch_readme_text", fetch_readme_text),
            mock.patch.object(ur, "fetch_huggingface_search", lambda query, is_dataset=False: []),
            mock.patch.object(ur, "fetch_serpapi_scholar",
                              lambda query, api_key: [scholar_result(answer) if isinstance(answer, str) else answer
                                                      for answer in scholar.get(query, [])]),
            mock.patch.object(ur.requests, "get", get),
            contextlib.redirect_stderr(io.StringIO()) as log,
        ):
            final, fake = self.run_collect(data, curated=curated or {},
                                           seeds=[f"https://github.com/{name}" for name in readmes],
                                           headers=self.TOKEN_HEADERS if token else {}, table=table,
                                           rest={**{name.lower(): seed_meta(name) for name in readmes}, **(rest or {})},
                                           skip_search=False, pinned=pinned,
                                           keywords=self.SCHOLAR_KEYWORDS if scholar else ())
        self.seed_pass_log = log.getvalue()
        return final, fake, urls

    def test_seed_pass_skips_saved_papers_and_models(self):
        """Saved papers and models are found by their page URL, so they aren't looked up again (#28). The dataset's id
        has capitals, as many Hugging Face ids do, and the list that links it counts all the same (#42)."""
        saved_paper = {"type": "paper", "source": "arxiv", "full_name": "Saved Paper",
                       "html_url": "https://arxiv.org/abs/2401.00001", "description": "Authors: A. An abstract.",
                       "pushed_at": RECENT_PUSH}
        saved_dataset = {"type": "huggingface_dataset", "source": "huggingface", "full_name": "Quant/Ticks",
                         "html_url": "https://huggingface.co/datasets/Quant/Ticks", "description": "Tick data",
                         "stargazers_count": 10, "downloads": 1000, "pushed_at": RECENT_PUSH}
        readme = "\n".join([
            "http://arxiv.org/abs/2401.00001",  # saved, linked over http
            "https://arxiv.org/abs/2401.00002",
            "https://huggingface.co/datasets/Quant/Ticks",
            "https://papers.ssrn.com/sol3/papers.cfm?abstract_id=123",
        ])
        final, _, urls = self.run_seed_pass(
            readme,
            {"Research Papers & Articles": [saved_paper], "AI Models & Datasets": [saved_dataset]},
            arxiv=arxiv_feed(("http://arxiv.org/abs/2401.00002v1", "Optimal Execution")),
            huggingface=FakeHuggingFace(api={"datasets/Quant/Ticks": hf_item("Quant/Ticks", 10, 1000)}),
        )
        # The saved dataset is looked up once, as every saved one is refreshed, and the seed pass doesn't look
        # it up again. Listed, its card is read (#33).
        self.assertEqual(urls, [
            "https://huggingface.co/api/datasets/Quant/Ticks",
            "https://export.arxiv.org/api/query?id_list=2401.00002&max_results=1",
            "https://huggingface.co/datasets/Quant/Ticks/raw/main/README.md",
        ])
        listed = sorted((cat, r["html_url"]) for cat, repos in final.items() for r in repos)
        self.assertEqual(listed, [
            ("AI Models & Datasets", "https://huggingface.co/datasets/Quant/Ticks"),
            ("Research Papers & Articles", "https://arxiv.org/abs/2401.00001"),
            ("Research Papers & Articles", "https://arxiv.org/abs/2401.00002"),
            ("Source Lists", f"https://github.com/{self.SEED}"),
        ])
        # The saved paper and dataset count the list that links them too, and the list doesn't count itself (#42).
        self.assertEqual({r["html_url"]: r["seed_sources"] for repos in final.values() for r in repos}, {
            "https://huggingface.co/datasets/Quant/Ticks": [self.SEED],
            "https://arxiv.org/abs/2401.00001": [self.SEED],
            "https://arxiv.org/abs/2401.00002": [self.SEED],
            f"https://github.com/{self.SEED}": [],
        })

    def test_seed_pass_lists_only_popular_huggingface_links(self):
        """A model or dataset a seed list links needs 5 likes or 500 downloads too, and only a listed one's card
        is read (#33)."""
        readme = "https://huggingface.co/quant/popular-model and https://huggingface.co/datasets/quant/quiet-data"
        huggingface = FakeHuggingFace(
            api={"models/quant/popular-model": hf_item("quant/popular-model", 12, 40, task="time-series-forecasting"),
                 "datasets/quant/quiet-data": hf_item("quant/quiet-data", 0, 499)},
            cards={"quant/popular-model": "# Popular\n\nForecasts intraday volatility of the largest US stocks.\n"},
        )
        final, _, _ = self.run_seed_pass(readme, {}, huggingface=huggingface)
        self.assertEqual([(r["full_name"], r["description"]) for r in final["AI Models & Datasets"]],
                         [("quant/popular-model", "Forecasts intraday volatility of the largest US stocks.")])
        self.assertCountEqual(huggingface.requests,
                              ["models/quant/popular-model", "datasets/quant/quiet-data", "quant/popular-model"])

    def test_seed_pass_lists_huggingface_links_without_the_domain_check(self):
        """A seed list's links don't have to pass the domain check that search results do: the list is about finance,
        and the id is all the check could read before the card is. FinSearchComp's id names no finance term, and a
        seed list links it (#15)."""
        readme = "https://huggingface.co/datasets/ByteSeedXpert/FinSearchComp"
        card = ("This repository contains the FinSearchComp dataset, a benchmark for evaluating financial search and "
                "reasoning capabilities of LLM-based agents.")
        huggingface = FakeHuggingFace(
            api={"datasets/ByteSeedXpert/FinSearchComp": hf_item("ByteSeedXpert/FinSearchComp", 20, 4588)},
            cards={"datasets/ByteSeedXpert/FinSearchComp": card},
        )
        final, _, _ = self.run_seed_pass(readme, {}, huggingface=huggingface)
        self.assertEqual([(r["full_name"], r["description"], r.get("search_keyword"))
                          for r in final["AI Models & Datasets"]],
                         [("ByteSeedXpert/FinSearchComp", card, None)])

    def test_seed_pass_looks_repos_up_with_graphql(self):
        """Repos linked from a seed list are looked up together with GraphQL, not with a REST request each (#28)."""
        readme = "\n".join([
            "https://github.com/new/engine",
            "https://github.com/New/Engine",  # the same repo, looked up once
            "https://github.com/old/name",  # renamed to New/Name, a name with capitals
            "https://github.com/gone/repo",  # not found
            "https://github.com/tiny/repo",  # too few stars
            "https://github.com/Saved/Engine",  # already listed as saved/engine, so not looked up
        ])
        table = {
            "saved/engine": gql_node(1, "saved/engine"),
            "new/engine": gql_node(2, "new/engine"),
            "old/name": gql_node(3, "New/Name"),
            "tiny/repo": gql_node(4, "tiny/repo", stars=5),
        }
        final, fake, urls = self.run_seed_pass(readme, {"Backtesting": [saved_record("saved/engine")]}, table=table)
        # The first query is the refresh of the saved repo and the seed list.
        self.assertEqual(fake.queries[1:], [["gone/repo", "new/engine", "old/name", "tiny/repo"]])
        self.assertEqual(urls, [])
        # Each repo the list links counts it: the saved one, and the renamed one, linked by its old name (#42).
        listed = sorted((cat, r["full_name"], r["seed_sources"]) for cat, repos in final.items() for r in repos)
        self.assertEqual(listed, [
            ("Backtesting", "New/Name", [self.SEED]),
            ("Backtesting", "new/engine", [self.SEED]),
            ("Backtesting", "saved/engine", [self.SEED]),
            ("Source Lists", self.SEED, []),
        ])
        self.assertEqual({r.get("type") for r in final["Backtesting"]}, {"github"})

    def test_a_repo_counts_each_seed_list_that_links_it(self):
        """A repo counts each seed list that links it, in any case, however the run found it: from a list, by its
        searches, or saved by the last run. A list's link to itself doesn't count. Each list adds to the repo's
        score, so a repo that two lists link ranks above one that one list links and that has 50 more stars. The
        lists are saved with each entry, and a run that can't read them ranks by those (#42)."""
        lists = {
            "seed/one": "https://github.com/one/engine https://github.com/both/engine https://github.com/found/engine "
                        "https://github.com/saved/engine https://github.com/Seed/One https://github.com/seed/two",
            "seed/two": "https://github.com/Both/Engine and https://github.com/SAVED/Engine",
        }
        table = {"one/engine": gql_node(1, "one/engine", stars=250, forks=0),
                 "both/engine": gql_node(2, "both/engine", stars=200, forks=0),
                 "saved/engine": gql_node(3, "saved/engine", stars=60, forks=0)}
        found = saved_record("found/engine", id=4, stars=100, stargazers_count=100)
        final, _, _ = self.run_seed_pass(lists, {"Backtesting": [saved_record("saved/engine", id=3)]}, table=table,
                                         search=[found])
        linked = {
            "both/engine": ["seed/one", "seed/two"],
            "one/engine": ["seed/one"],
            "saved/engine": ["seed/one", "seed/two"],
            "found/engine": ["seed/one"],
        }

        def check(entries):
            self.assertEqual({r["full_name"]: r["seed_sources"] for r in entries}, linked)
            names = [r["full_name"] for r in entries]
            self.assertLess(names.index("both/engine"), names.index("one/engine"))

        check(final["Backtesting"])
        self.assertEqual({r["full_name"]: r["seed_sources"] for r in final["Source Lists"]},
                         {"seed/one": [], "seed/two": ["seed/one"]})
        ur.save_data(final)
        saved = json.loads(ur.DATA_PATH.read_text(encoding="utf-8"))
        check(saved["Backtesting"])
        again, _, _ = self.run_seed_pass(lists, saved, search=[found], token=False)
        check(again["Backtesting"])

    def test_a_list_the_run_cant_read_keeps_what_it_linked_last_time(self):
        """A seed list whose README the run can't read keeps the links the last run saved for it, so a failed
        request doesn't cost a repo its place for a day. A list the run reads counts only if it links the repo now,
        and one that isn't in data/seed_sources.txt any more counts for nothing (#42)."""
        saved = saved_record("saved/engine", id=3, seed_sources=["seed/gone", "seed/one", "seed/two"])
        lists = {"seed/one": "", "seed/two": "https://github.com/other/engine"}
        final, _, _ = self.run_seed_pass(lists, {"Backtesting": [saved]},
                                         table={"saved/engine": gql_node(3, "saved/engine")})
        self.assertEqual([(r["full_name"], r["seed_sources"]) for r in final["Backtesting"]],
                         [("saved/engine", ["seed/one"])])

    def test_a_seed_list_counts_once_whatever_the_case_of_its_name(self):
        """A seed list counts under its lower-case owner/name, however data/seed_sources.txt writes it: a repo it
        links for the first time counts it under that name, and a repo the last run saved it for counts it once. Only
        the list links new/engine, so the run must read it (#42)."""
        saved = saved_record("saved/engine", id=3, seed_sources=["seed/two"])
        table = {"saved/engine": gql_node(3, "saved/engine"), "new/engine": gql_node(4, "new/engine")}
        readme = "https://github.com/saved/engine https://github.com/new/engine"
        final, _, _ = self.run_seed_pass({"Seed/Two": readme}, {"Backtesting": [saved]}, table=table)
        self.assertEqual({r["full_name"]: r["seed_sources"] for r in final["Backtesting"]},
                         {"new/engine": ["seed/two"], "saved/engine": ["seed/two"]})

    def test_a_renamed_repo_counts_the_lists_that_link_its_old_name(self):
        """A saved repo that was renamed counts a list that links it by its old name, which isn't looked up again.
        The new name has capitals, as many do, and names are matched in lower case. Without a token, the run doesn't
        learn of the rename, and the searches find the repo under its new name: it keeps the lists saved for its old
        name, matched by its id (#42)."""
        final, fake, _ = self.run_seed_pass("https://github.com/Old/Name",
                                            {"Backtesting": [saved_record("old/name", id=5)]},
                                            table={"old/name": gql_node(5, "New/Name")})
        self.assertEqual([(r["full_name"], r["seed_sources"]) for r in final["Backtesting"]],
                         [("New/Name", [self.SEED])])
        self.assertEqual(fake.queries[1:], [])

        saved = saved_record("old/name", id=5, seed_sources=[self.SEED])
        final, _, _ = self.run_seed_pass("", {"Backtesting": [saved]}, token=False,
                                         search=[saved_record("New/Name", id=5)])
        self.assertEqual([(r["full_name"], r["seed_sources"]) for r in final["Backtesting"]],
                         [("New/Name", [self.SEED])])

    def test_a_record_kept_for_another_lookup_counts_only_the_lists_the_run_couldnt_read(self):
        """A record kept in Candidates to Review for the next run's lookup is under a curated repo's name, so the lists
        that link that name, or its link, link the curated repo, not the record's repo: it isn't credited with them.
        It keeps the lists it was saved with that the run couldn't read, as any record does, and a list that isn't in
        data/seed_sources.txt any more counts for nothing (#42, #44)."""
        opt = "Options pricing library with Black-Scholes, implied volatility and Greeks"
        mine = saved_record("a/new", id=1, stars=300, stargazers_count=300, description=self.ARB_DESC)
        other = saved_record("a/new", id=9, stars=400, stargazers_count=400, description=opt,
                             seed_sources=["seed/gone", "seed/one", "seed/two"])
        table = {"a/old": gql_node(1, "a/new", stars=300, description=self.ARB_DESC),
                 "a/new": gql_node(1, "a/new", stars=300, description=self.ARB_DESC)}
        final, _, _ = self.run_seed_pass({"seed/one": "https://github.com/a/new", "seed/two": ""},
                                         {"Risk Modeling": [mine], "Derivatives & Options Pricing": [other]},
                                         table=table, curated={"a/old": {"category": "Risk Modeling", "id": 1}},
                                         by_id={9: 500})
        self.assertEqual([(r["full_name"], r["id"], r["seed_sources"]) for r in final["Risk Modeling"]],
                         [("a/new", 1, ["seed/one"])])
        self.assertEqual([(r["full_name"], r["id"], r["seed_sources"]) for r in final["Candidates to Review"]],
                         [("a/new", 9, ["seed/two"])])

    def test_candidates_are_saved_with_their_seed_lists(self):
        """A candidate is saved with the seed lists that link it, as a listed entry is, for a run that lists it
        without reading the lists (#42)."""
        tmp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(tmp_dir.cleanup)
        tmp = Path(tmp_dir.name)
        listed = saved_record("listed/engine", id=1, seed_sources=["seed/one"])
        candidate = saved_record("some/tool", id=2, seed_sources=["seed/one", "seed/two"])
        with mock.patch.multiple(ur, DATA_DIR=tmp, DATA_PATH=tmp / "github_repos.json",
                                 CANDIDATES_JSON_PATH=tmp / "candidates.json",
                                 CANDIDATES_MD_PATH=tmp / "candidates.md"):
            ur.save_data({"Backtesting": [listed], "Candidates to Review": [candidate]})
        saved = json.loads((tmp / "github_repos.json").read_text(encoding="utf-8"))
        candidates = json.loads((tmp / "candidates.json").read_text(encoding="utf-8"))
        self.assertEqual([r["seed_sources"] for r in saved["Backtesting"]], [["seed/one"]])
        self.assertEqual([r["seed_sources"] for r in candidates], [["seed/one", "seed/two"]])

    def test_the_candidates_log_lists_the_records_kept_for_another_lookup_under_a_heading(self):
        """The candidates log lists the records kept only so the next run looks them up again under a heading of their
        own, after the other candidates and before the stale repos. The saved record keeps the mark, and only it: a run
        that can't look it up either keeps it again, and the data test doesn't count it (#44)."""
        tmp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(tmp_dir.cleanup)
        tmp = Path(tmp_dir.name)
        unsorted = saved_record("some/tool", description="Tools for quants")
        kept = dict(saved_record("a/new", id=9, description="Options pricing library"), saved_under_taken_name=True)
        stale = dict(saved_record("old/engine", pushed_at="2019-03-07T21:49:49Z"), stale_section="Backtesting")
        heading = "\n## Saved under another repo's name\n"
        stale_heading = f"\n## Not pushed to in {ur.STALE_AFTER_DAYS // 365} years\n"
        logs = []
        with mock.patch.multiple(ur, DATA_DIR=tmp, DATA_PATH=tmp / "github_repos.json",
                                 CANDIDATES_JSON_PATH=tmp / "candidates.json",
                                 CANDIDATES_MD_PATH=tmp / "candidates.md"):
            for candidates in ([unsorted, kept, stale], [unsorted, stale]):
                ur.save_data({"Backtesting": [], "Candidates to Review": candidates})
                logs.append((tmp / "candidates.md").read_text(encoding="utf-8"))
            saved = json.loads((tmp / "candidates.json").read_text(encoding="utf-8"))
            ur.save_data({"Backtesting": [], "Candidates to Review": [kept]})
            saved_kept = json.loads((tmp / "candidates.json").read_text(encoding="utf-8"))
        self.assertEqual([c["full_name"] for c in saved], ["some/tool", "old/engine"])
        self.assertEqual([(c["full_name"], c["id"]) for c in saved_kept], [("a/new", 9)])
        self.assertIs(saved_kept[0].get("saved_under_taken_name"), True)
        self.assertEqual([c for c in saved if "saved_under_taken_name" in c], [])
        with_kept, without = logs
        others, rest = with_kept.split(heading)
        kept_part, stale_part = rest.split(stale_heading)
        self.assertIn("- [some/tool](https://github.com/some/tool) — Tools for quants", others)
        self.assertNotIn("a/new", others)
        self.assertIn("- [a/new](https://github.com/a/new) — Options pricing library", kept_part)
        # Also true of a record an earlier run kept, under a name this run found nothing under.
        self.assertIn("this run or an earlier one", kept_part)
        self.assertIn("its link may open another repo, or nothing", kept_part)
        self.assertNotIn("some/tool", kept_part)
        self.assertNotIn("old/engine", kept_part)
        self.assertNotIn("a/new", stale_part)
        self.assertNotIn(heading, without)

    def test_the_candidates_log_lists_stale_repos_last_with_their_sections(self):
        """The candidates log lists the repos kept out as stale after the other candidates, under a heading, each with
        the section it would be in. The saved candidates don't keep the section: each run works it out again (#42)."""
        tmp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(tmp_dir.cleanup)
        tmp = Path(tmp_dir.name)
        stale = dict(saved_record("old/engine", pushed_at="2019-03-07T21:49:49Z"), stale_section="Backtesting")
        unsorted = saved_record("some/tool", description="Tools for quants")
        heading = f"\n## Not pushed to in {ur.STALE_AFTER_DAYS // 365} years\n"
        logs, saved = [], []
        with mock.patch.multiple(ur, DATA_DIR=tmp, DATA_PATH=tmp / "github_repos.json",
                                 CANDIDATES_JSON_PATH=tmp / "candidates.json",
                                 CANDIDATES_MD_PATH=tmp / "candidates.md"):
            for candidates in ([stale, unsorted], [stale], [unsorted], []):
                ur.save_data({"Backtesting": [], "Candidates to Review": candidates})
                logs.append((tmp / "candidates.md").read_text(encoding="utf-8"))
                saved.append(json.loads((tmp / "candidates.json").read_text(encoding="utf-8")))
        self.assertEqual([(c["full_name"], "stale_section" in c) for c in saved[0]],
                         [("old/engine", False), ("some/tool", False)])
        both, only_stale, only_unsorted, none = logs
        self.assertIn("**Total candidates pending review:** 2", both)
        others, stale_part = both.split(heading)
        self.assertIn("- [some/tool](https://github.com/some/tool) — Tools for quants", others)
        self.assertNotIn("old/engine", others)
        self.assertIn("- [old/engine](https://github.com/old/engine) — ", stale_part)
        self.assertIn(" · updated 2019-03-07 · would be in Backtesting\n", stale_part)
        self.assertNotIn("some/tool", stale_part)
        self.assertNotIn("_No candidates pending review._", only_stale)
        self.assertNotIn(heading, only_unsorted)
        self.assertIn("_No candidates pending review._", none)
        self.assertNotIn(heading, none)

    def test_a_stale_repo_stays_a_candidate_from_run_to_run(self):
        """A saved repo nobody has pushed to for STALE_AFTER_DAYS gives its place to the section's other repos, goes
        to Candidates to Review, and is saved there without its section. The next run, which loads it from there,
        keeps it out of the section again (#42)."""
        fresh = [saved_record(f"dev/engine{i}", stars=100 + i, stargazers_count=100 + i)
                 for i in range(ur.CATEGORY_LIMIT)]
        stale = saved_record("old/engine", stars=5000, stargazers_count=5000,
                             pushed_at=pushed_days_ago(ur.STALE_AFTER_DAYS + 30))
        names = sorted(repo["full_name"] for repo in fresh)
        final, _ = self.run_collect({"Backtesting": fresh + [stale]}, curated={}, seeds=[], headers={})
        self.assertEqual(sorted(r["full_name"] for r in final["Backtesting"]), names)
        self.assertEqual([(r["full_name"], r.get("stale_section")) for r in final["Candidates to Review"]],
                         [("old/engine", "Backtesting")])
        ur.save_data(final)  # to run_collect()'s files
        saved = json.loads(ur.DATA_PATH.read_text(encoding="utf-8"))
        candidates = json.loads(ur.CANDIDATES_JSON_PATH.read_text(encoding="utf-8"))
        self.assertEqual([(c["full_name"], "stale_section" in c) for c in candidates], [("old/engine", False)])
        again, _ = self.run_collect(saved, curated={}, seeds=[], headers={}, candidates=candidates)
        self.assertEqual(sorted(r["full_name"] for r in again["Backtesting"]), names)
        self.assertEqual([(r["full_name"], r.get("stale_section")) for r in again["Candidates to Review"]],
                         [("old/engine", "Backtesting")])

    def test_pinned_papers_are_never_cut(self):
        """An old pinned paper keeps its place among more than 50 newer papers, and is listed by date (#58)."""
        def paper(arxiv_id, pushed_at):
            return {"type": "paper", "source": "arxiv", "full_name": f"Paper {arxiv_id}",
                    "html_url": ur.arxiv_url(arxiv_id), "description": "Authors: A. An abstract.",
                    "pushed_at": pushed_at}
        old = paper("1706.10059", "2017-06-30T00:00:00Z")
        data = {"Research Papers & Articles": [paper(f"2601.{i:05d}", RECENT_PUSH) for i in range(55)] + [old]}
        final, _ = self.run_collect(data, curated={}, seeds=[], headers={})
        unpinned = [r["html_url"] for r in final["Research Papers & Articles"]]
        final, _ = self.run_collect(data, curated={}, seeds=[], headers={}, pinned=["1706.10059"])
        pinned = [r["html_url"] for r in final["Research Papers & Articles"]]
        self.assertEqual((len(unpinned), len(pinned)), (50, 50))
        self.assertNotIn(old["html_url"], unpinned)
        self.assertEqual(pinned[-1], old["html_url"])

    def test_seed_pass_looks_up_pinned_papers(self):
        """Pinned papers that aren't saved are looked up with the linked ones, even when no list links them, and
        those arXiv doesn't return are reported, whether a list links them or not (#58). They aren't looked up
        again (#61)."""
        saved_pinned = {"type": "paper", "source": "arxiv", "full_name": "Deep Hedging",
                        "html_url": "https://arxiv.org/abs/1802.03042", "description": "Authors: A. An abstract.",
                        "pushed_at": "2018-02-08T00:00:00Z"}
        # 1706.10059 and 2412.88888 are pinned too, and arXiv doesn't return 2412.88888.
        readme = ("https://arxiv.org/abs/2401.00002\nhttps://arxiv.org/pdf/1706.10059v2\n"
                  "https://arxiv.org/abs/2412.88888\n")
        feed = arxiv_feed(("http://arxiv.org/abs/2401.00002v1", "Optimal Execution"),
                          ("http://arxiv.org/abs/1706.10059v2", "Portfolio Management"),
                          ("http://arxiv.org/abs/1904.00745v4", "Deep Learning in Asset Pricing"))
        pinned = ["1706.10059", "1802.03042", "1904.00745", "2412.88888", "2412.99999"]
        final, _, urls = self.run_seed_pass(readme, {"Research Papers & Articles": [saved_pinned]}, arxiv=feed,
                                            pinned=pinned)
        # One request, without the saved paper
        self.assertEqual(urls, ["https://export.arxiv.org/api/query"
                                "?id_list=1706.10059,1904.00745,2401.00002,2412.88888,2412.99999&max_results=5"])
        papers = {r["html_url"].rsplit("/", 1)[1]: r for r in final["Research Papers & Articles"]}
        self.assertEqual(sorted(papers), ["1706.10059", "1802.03042", "1904.00745", "2401.00002"])
        self.assertEqual(papers["1706.10059"]["seed_sources"], [self.SEED])
        self.assertEqual(papers["1904.00745"]["seed_sources"], [])  # no list links it
        for arxiv_id in ("2412.88888", "2412.99999"):  # one linked, one not
            self.assertIn(f"Pinned paper {arxiv_id} isn't listed: arXiv didn't return it", self.seed_pass_log)
        self.assertEqual(self.seed_pass_log.count("Pinned paper"), 2)

    def test_seed_pass_lists_papers_saved_as_scholar_results(self):
        """A pinned paper, or one a list links, that's saved as a Google Scholar result is looked up, and listed
        as an arXiv paper in its place. So it stays listed when the day's Scholar results replace the saved
        ones (#32)."""
        pinned, linked = saved_scholar_result("pinned", 1), saved_scholar_result("linked", 1)
        pinned["html_url"], linked["html_url"] = "https://arxiv.org/abs/1706.10059", "https://arxiv.org/abs/2401.00002"
        feed = arxiv_feed(("http://arxiv.org/abs/1706.10059v2", "Portfolio Management"),
                          ("http://arxiv.org/abs/2401.00002v1", "Optimal Execution"))
        final, _, _ = self.run_seed_pass("https://arxiv.org/abs/2401.00002\n",
                                         {"Research Papers & Articles": [pinned, linked]}, arxiv=feed,
                                         pinned=["1706.10059"], scholar={"alpha": ["a1"]})
        sources = {r["html_url"]: r["source"] for r in final["Research Papers & Articles"]}
        self.assertEqual(sources, {"https://arxiv.org/abs/1706.10059": "arxiv",
                                   "https://arxiv.org/abs/2401.00002": "arxiv",
                                   "https://scholar.example/a1": "scholar"})

    def test_pinned_papers_are_looked_up_without_a_token(self):
        """Without a token, the seed pass doesn't run, and the pinned papers that aren't saved as arXiv papers are
        looked up on their own, in one request, with or without a SerpApi key. One saved as a Google Scholar result
        is listed as an arXiv paper in its place, as it is with a token, so it stays listed when the day's Scholar
        results replace the saved ones, even when one of them links it. Those arXiv doesn't return are reported
        (#61)."""
        saved_pin = saved_scholar_result("pinned", 1)
        saved_pin["html_url"] = "https://arxiv.org/abs/1706.10059"
        feed = arxiv_feed(("http://arxiv.org/abs/1706.10059v2", "Portfolio Management"),
                          ("http://arxiv.org/abs/1904.00745v4", "Deep Learning in Asset Pricing"))
        # 2401.00001 is saved as an arXiv paper, and arXiv doesn't return 2412.99999.
        pinned = ["1706.10059", "1904.00745", "2401.00001", "2412.99999"]
        scholar = {"alpha": [{"title": "Portfolio Management", "link": "https://arxiv.org/abs/1706.10059"}, "a1"]}
        final, _, urls = self.run_seed_pass("", {"Research Papers & Articles": [saved_pin, self.ARXIV_PAPER]},
                                            arxiv=feed, pinned=pinned, scholar=scholar, token=False)
        self.assertEqual(urls, ["https://export.arxiv.org/api/query"
                                "?id_list=1706.10059,1904.00745,2412.99999&max_results=3"])
        sources = {r["html_url"]: r["source"] for r in final["Research Papers & Articles"]}
        self.assertEqual(sources, {"https://arxiv.org/abs/1706.10059": "arxiv",
                                   "https://arxiv.org/abs/1904.00745": "arxiv",
                                   "https://arxiv.org/abs/2401.00001": "arxiv",
                                   "https://scholar.example/a1": "scholar"})
        self.assertEqual([line for line in self.seed_pass_log.splitlines() if line.startswith("Pinned paper")],
                         ["Pinned paper 2412.99999 isn't listed: arXiv didn't return it"])
        # Without a SerpApi key too, as in most local runs.
        final, _, urls = self.run_seed_pass("", {"Research Papers & Articles": [self.ARXIV_PAPER]}, arxiv=feed,
                                            pinned=["1904.00745", "2401.00001"], token=False)
        self.assertEqual(urls, ["https://export.arxiv.org/api/query?id_list=1904.00745&max_results=1"])
        self.assertEqual(sorted(r["html_url"] for r in final["Research Papers & Articles"]),
                         ["https://arxiv.org/abs/1904.00745", "https://arxiv.org/abs/2401.00001"])

    def test_a_run_without_search_reports_pinned_papers_that_arent_listed(self):
        """A run with --skip-search looks no pinned paper up, and reports each one that isn't listed: one that isn't
        saved as an arXiv paper, such as one saved as a Google Scholar result that expired. One saved as a Scholar
        result that hasn't expired is listed (#61)."""
        fresh, expired = saved_scholar_result("fresh", 1), saved_scholar_result("expired", 31)
        fresh["html_url"], expired["html_url"] = "https://arxiv.org/abs/1706.10059", "https://arxiv.org/abs/1802.03042"
        urls = []

        def get(url, **kwargs):
            urls.append(url)
            raise UnexpectedCall(f"unexpected HTTP GET: {url}")

        pinned = ["1706.10059", "1802.03042", "2401.00001", "2412.99999"]
        with mock.patch.object(ur.requests, "get", get), contextlib.redirect_stderr(io.StringIO()) as log:
            final, _ = self.run_collect({"Research Papers & Articles": [fresh, expired, self.ARXIV_PAPER]},
                                        curated={}, seeds=[], headers={}, pinned=pinned)
        self.assertEqual(urls, [])
        self.assertEqual(sorted(r["html_url"] for r in final["Research Papers & Articles"]),
                         ["https://arxiv.org/abs/1706.10059", "https://arxiv.org/abs/2401.00001"])
        report = "isn't listed: it isn't saved as an arXiv paper, and --skip-search doesn't look it up"
        self.assertEqual([line for line in log.getvalue().splitlines() if line.startswith("Pinned paper")],
                         [f"Pinned paper 1802.03042 {report}", f"Pinned paper 2412.99999 {report}"])

    SCHOLAR_KEYWORDS = ("alpha", "beta", "gamma", "delta")
    ARXIV_PAPER = {"type": "paper", "source": "arxiv", "full_name": "An arXiv Paper", "pushed_at": RECENT_PUSH,
                   "html_url": "https://arxiv.org/abs/2401.00001", "description": "Authors: A. An abstract."}

    def run_scholar_search(self, data, results):
        """Run collect_repositories() with discovery on, a SerpApi key and no GitHub token.

        The four SCHOLAR_KEYWORDS are searched. Scholar answers each with `results[keyword]`, best first,
        or with nothing: a name stands for scholar_result(name). Returns the final lists.
        """
        searched = []

        def fetch_serpapi_scholar(query, api_key):
            self.assertEqual(api_key, "test-serpapi-key")
            searched.append(query)
            answers = results.get(query, [])
            return [scholar_result(answer) if isinstance(answer, str) else answer for answer in answers]

        with (
            mock.patch.object(ur, "get_api_key", lambda name: "test-serpapi-key" if name == "SERPAPI_KEY" else None),
            mock.patch.object(ur, "search_repositories", lambda query, headers: []),
            mock.patch.object(ur, "fetch_huggingface_search", lambda query, is_dataset=False: []),
            mock.patch.object(ur, "fetch_serpapi_scholar", fetch_serpapi_scholar),
            contextlib.redirect_stderr(io.StringIO()),
        ):
            final, _ = self.run_collect(data, curated={}, seeds=[], headers={}, skip_search=False,
                                        keywords=self.SCHOLAR_KEYWORDS)
        self.assertEqual(searched, list(self.SCHOLAR_KEYWORDS))
        return final

    def test_scholar_results_replace_the_saved_ones_ten_at_most(self):
        """A run's Scholar results replace the saved ones, up to 10: each keyword's best result, then each one's
        second, and so on. Links already listed, even by another of the day's keywords, are skipped, and so are
        results without a link (#32)."""
        data = {"Research Papers & Articles": [saved_scholar_result("saved", 1), saved_scholar_result("again", 1),
                                               self.ARXIV_PAPER]}
        results = {
            # alpha's second result is the arXiv paper, which is listed already. gamma's best has no link, and
            # delta's second is beta's best.
            "alpha": ["again", {"title": "An arXiv Paper", "link": self.ARXIV_PAPER["html_url"]}, "a3", "a4", "a5"],
            "beta": ["b1", "b2", "b3", "b4", "b5"],
            "gamma": [{"title": "A citation"}, "c1"],
            "delta": ["d1", "b1", "d3", "d4", "d5"],
        }
        papers = self.run_scholar_search(data, results)["Research Papers & Articles"]
        # Scholar results are still listed first, and the arXiv paper is listed as it was.
        self.assertEqual([paper["html_url"].rsplit("/", 1)[1] for paper in papers],
                         ["again", "b1", "d1", "b2", "c1", "a3", "b3", "d3", "a4", "b4", "2401.00001"])
        self.assertEqual([paper["search_keyword"] for paper in papers[:10]],
                         ["alpha", "beta", "delta", "beta", "gamma", "alpha", "beta", "delta", "alpha", "beta"])
        self.assertEqual(papers[-1]["source"], "arxiv")
        again = papers[0]
        self.assertEqual((again["type"], again["source"], again["full_name"], again["pushed_at"]),
                         ("paper", "scholar", "Paper again", None))
        self.assertEqual(again["description"], "A Author - Journal, 2024 - example.org. An abstract.")
        self.assertLess(dt.datetime.now(dt.timezone.utc) - ur.parse_date(again["found_at"]), dt.timedelta(minutes=1))
        self.assertEqual({paper["found_at"] for paper in papers[:10]}, {again["found_at"]})

    def test_scholar_results_stay_while_searches_find_nothing(self):
        """Scholar results are saved with the date they were found, and stay listed while later searches find
        nothing (#32)."""
        first = self.run_scholar_search({"Research Papers & Articles": [self.ARXIV_PAPER]}, {"beta": ["b1", "b2"]})
        ur.save_data(first)
        saved = json.loads(ur.DATA_PATH.read_text(encoding="utf-8"))
        found_at = first["Research Papers & Articles"][0]["found_at"]
        self.assertEqual([paper.get("found_at") for paper in saved["Research Papers & Articles"]],
                         [found_at, found_at, None])
        self.assertNotIn("found_at", saved["Research Papers & Articles"][2])  # saved for Scholar results only

        papers = self.run_scholar_search(saved, {})["Research Papers & Articles"]
        self.assertEqual([(paper["html_url"], paper.get("found_at")) for paper in papers],
                         [("https://scholar.example/b1", found_at), ("https://scholar.example/b2", found_at),
                          (self.ARXIV_PAPER["html_url"], None)])

    def test_scholar_results_expire_30_days_after_they_were_found(self):
        """Saved Scholar results are dropped 30 days after they were found, and at once if saved before that date
        was kept, whether a search finds nothing or none runs (#32)."""
        data = {"Research Papers & Articles": [
            saved_scholar_result("29-days", 29),
            saved_scholar_result("30-days", 30),
            saved_scholar_result("undated", None),
        ]}
        without_search, _ = self.run_collect(data, curated={}, seeds=[], headers={})
        finding_nothing = self.run_scholar_search(data, {})
        for final in (without_search, finding_nothing):
            self.assertEqual([paper["html_url"] for paper in final["Research Papers & Articles"]],
                             ["https://scholar.example/29-days"])

    def test_a_scholar_results_entry_gives_its_first_author_year_and_first_sentence(self):
        """The year comes from the publication details, and the saved description keeps them all (#35)."""
        details = "D Heath, R Jarrow, A Morton - Econometrica: Journal of the Econometric …, 1992 - JSTOR"
        snippet = "This paper presents a unifying theory for valuing contingent claims. … under a stochastic"
        result = {"title": "Bond pricing and the term structure of interest rates", "snippet": snippet,
                  "link": "https://www.jstor.org/stable/2951677", "publication_info": {"summary": details}}
        papers = self.run_scholar_search({}, {"alpha": [result]})["Research Papers & Articles"]
        self.assertEqual([ur.repo_to_markdown(paper) for paper in papers], [
            "- [Bond pricing and the term structure of interest rates](https://www.jstor.org/stable/2951677) — "
            "D Heath et al., 1992. This paper presents a unifying theory for valuing contingent claims.",
        ])
        self.assertEqual(papers[0]["description"], f"{details}. {snippet}")

    def run_huggingface(self, saved, huggingface, keywords=(), skip_search=False):
        """Run collect_repositories() with `saved` as the saved AI Models & Datasets list, against `huggingface`,
        a FakeHuggingFace. GitHub's search, seed lists and Google Scholar find nothing, and Hugging Face is
        searched for `keywords`. Returns the final lists.
        """
        with (
            mock.patch.object(ur, "get_api_key", lambda name: None),
            mock.patch.object(ur, "search_repositories", lambda query, headers: []),
            mock.patch.object(ur.requests, "get", huggingface),
            contextlib.redirect_stderr(io.StringIO()),
        ):
            final, _ = self.run_collect({"AI Models & Datasets": saved}, curated={}, seeds=[], headers={},
                                        skip_search=skip_search, keywords=keywords)
        return final

    def test_saved_huggingface_entries_are_looked_up_again(self):
        """Saved models and datasets are looked up again before they're held to 5 likes or 500 downloads, and each
        listed one is described by its card. A failed lookup or card request keeps the saved data (#33)."""
        # Saved before #33: the task as its description, and no date.
        gold = saved_hf_record("quant/gold-ppo", 3, 100, description="reinforcement-learning", pushed_at=None,
                               search_keyword="an old keyword")
        no_card = saved_hf_record("quant/no-card", 6, 0, description="time-series-forecasting", pushed_at=None)
        faded = saved_hf_record("quant/ticks", 10, 1000, is_dataset=True)
        busy = saved_hf_record("quant/busy-card", 8, 0, description="A summary from its card in an earlier run.")
        unreachable = saved_hf_record("quant/saved-model", 9, 50, description="A saved summary of the model.",
                                      pushed_at="2025-01-01T00:00:00Z", pipeline_tag="tabular-regression")
        huggingface = FakeHuggingFace(
            api={
                "models/quant/gold-ppo": hf_item("quant/gold-ppo", 40, 60, task="reinforcement-learning"),
                "models/quant/no-card": hf_item("quant/no-card", 6, 0, task="time-series-forecasting"),
                "datasets/quant/ticks": hf_item("quant/ticks", 0, 20),
                "models/quant/saved-model": 500,
                "models/quant/busy-card": hf_item("quant/busy-card", 8, 0, task="tabular-classification"),
            },
            cards={
                "quant/gold-ppo": "---\nlicense: mit\n---\n# Gold PPO\n\n"
                                  "A PPO agent that trades gold on 15-minute bars.\n",
                "quant/saved-model": 503,
                "quant/busy-card": 503,
            },
        )
        final = self.run_huggingface([gold, no_card, faded, busy, unreachable], huggingface)
        fields = ("stargazers_count", "downloads", "pushed_at", "pipeline_tag", "description", "search_keyword")
        self.assertEqual([{field: repo.get(field) for field in fields} for repo in final["AI Models & Datasets"]], [
            {"stargazers_count": 40, "downloads": 60, "pushed_at": RECENT_PUSH,
             "pipeline_tag": "reinforcement-learning", "description": "A PPO agent that trades gold on 15-minute bars.",
             "search_keyword": "an old keyword"},
            {"stargazers_count": 8, "downloads": 0, "pushed_at": RECENT_PUSH, "pipeline_tag": "tabular-classification",
             "description": "A summary from its card in an earlier run.", "search_keyword": None},
            {"stargazers_count": 6, "downloads": 0, "pushed_at": RECENT_PUSH, "pipeline_tag": "time-series-forecasting",
             "description": "", "search_keyword": None},
            {field: unreachable.get(field) for field in fields},
        ])
        # Each saved entry is looked up once, and only the listed ones' cards are read.
        self.assertEqual(huggingface.requests, [
            "models/quant/gold-ppo", "models/quant/no-card", "datasets/quant/ticks", "models/quant/busy-card",
            "models/quant/saved-model", "quant/gold-ppo", "quant/busy-card", "quant/no-card", "quant/saved-model",
        ])

    def test_huggingface_copies_keep_the_best_scored(self):
        """Models (or datasets) with one name under different owners are copies, and only the best-scored is kept.
        Names are compared without case or punctuation, and a model isn't a copy of a dataset (#33)."""
        saved = [
            saved_hf_record("sam/multi-agent-rl-trading-data", 33, 580, is_dataset=True),
            saved_hf_record("ada/Multi-Agent_RL_Trading_Data", 26, 1700, is_dataset=True),
            saved_hf_record("sam/Multi-Agent_RL_Trading_Data", 6, 10),
        ]
        final = self.run_huggingface(saved, FakeHuggingFace())  # lookups fail, so the saved data is kept
        self.assertEqual([(repo["type"], repo["full_name"]) for repo in final["AI Models & Datasets"]], [
            ("huggingface_dataset", "ada/Multi-Agent_RL_Trading_Data"),
            ("huggingface", "sam/Multi-Agent_RL_Trading_Data"),
        ])

    def test_huggingface_search_results_need_likes_or_downloads(self):
        """The day's search results need 5 likes or 500 downloads too. A model's date and task are asked for, and
        the task is labeled: it isn't the description of a listed model whose card can't be read without signing
        in, or whose card request fails (#33)."""
        huggingface = FakeHuggingFace(
            api={
                "models?alpha": [
                    hf_item("quant/lstm", 0, 263, task="time-series-forecasting"),
                    hf_item("quant/finbert", 100, 170000, pushed_at="2026-01-21T10:00:00.000Z",
                            task="text-classification"),
                    hf_item("quant/busy", 50, 0, task="reinforcement-learning"),
                ],
                "datasets?alpha": [hf_item("quant/news", 185, 12000)],
            },
            cards={"quant/finbert": 401, "datasets/quant/news": "Market tweets, labeled bullish, bearish or neutral.",
                   "quant/busy": 503},
        )
        final = self.run_huggingface([], huggingface, keywords=self.SCHOLAR_KEYWORDS)
        listed = final["AI Models & Datasets"]
        self.assertEqual([ur.repo_to_markdown(repo) for repo in listed], [
            "- [quant/finbert](https://huggingface.co/quant/finbert) — No description provided. "
            "🤗 · ❤️ 100 · ⬇️ 170,000 · updated 2026-01-21 · task text-classification",
            "- [quant/news](https://huggingface.co/datasets/quant/news) — Market tweets, labeled bullish, bearish or "
            f"neutral. 🤗 · ❤️ 185 · ⬇️ 12,000 · updated {RECENT_PUSH[:10]}",
            "- [quant/busy](https://huggingface.co/quant/busy) — No description provided. "
            f"🤗 · ❤️ 50 · ⬇️ 0 · updated {RECENT_PUSH[:10]} · task reinforcement-learning",
        ])
        cards_read = [key for key in huggingface.requests if "?" not in key]
        self.assertEqual(cards_read, ["quant/finbert", "datasets/quant/news", "quant/busy"])
        self.assertEqual([repo["search_keyword"] for repo in listed], ["alpha", "alpha", "alpha"])
        # The task is saved, for the next run's README.
        ur.save_data(final)
        saved = json.loads(ur.DATA_PATH.read_text(encoding="utf-8"))["AI Models & Datasets"]
        self.assertEqual([repo["pipeline_tag"] for repo in saved],
                         ["text-classification", None, "reinforcement-learning"])

    def test_the_days_search_results_must_pass_the_domain_check(self):
        """The day's search results must pass the domain check, by their ids, before their cards are read. Hugging
        Face's search for "SABR model" found a text-to-image model of a singer, whose id names no finance term (#15)."""
        huggingface = FakeHuggingFace(
            api={
                "models?SABR model": [
                    hf_item("mmaluchnick/sabrina-carpenter-flux-model", 12, 105, task="text-to-image"),
                    hf_item("quantlab/sabr-volatility-calibration", 8, 600),
                ],
                "datasets?SABR model": [],
            },
            cards={"quantlab/sabr-volatility-calibration": "Calibrates the SABR model to swaption volatility smiles."},
        )
        final = self.run_huggingface([], huggingface, keywords=("SABR model",))
        self.assertEqual([(repo["full_name"], repo["search_keyword"]) for repo in final["AI Models & Datasets"]],
                         [("quantlab/sabr-volatility-calibration", "SABR model")])
        self.assertEqual([key for key in huggingface.requests if "?" not in key],
                         ["quantlab/sabr-volatility-calibration"])

    def test_saved_search_results_must_pass_the_domain_check_on_every_run(self):
        """A saved search result is held to the domain check on every run, by its id and its card's summary, so a run
        drops one that fails without waiting 30 days for its keyword's next search. A seed list's link stays, though
        its id names no finance term (#15)."""
        singer = saved_hf_record("mmaluchnick/sabrina-carpenter-flux-model", 12, 105, pipeline_tag="text-to-image",
                                 description="You should use sabrina to trigger the image generation.",
                                 search_keyword="SABR model")
        benchmark = saved_hf_record("ByteSeedXpert/FinSearchComp", 20, 4588, is_dataset=True,
                                    description="A benchmark for evaluating financial search and reasoning.",
                                    seed_sources=["tom-roujiang/awesome-llm-quantitative-trading-papers"])
        # Hugging Face answers nothing, so both keep their saved data, and the searches find nothing.
        final = self.run_huggingface([singer, benchmark], FakeHuggingFace(), keywords=self.SCHOLAR_KEYWORDS)
        self.assertEqual([repo["full_name"] for repo in final["AI Models & Datasets"]],
                         ["ByteSeedXpert/FinSearchComp"])

    def test_skip_search_asks_nothing_of_huggingface(self):
        """A run without search doesn't look saved models and datasets up, or read their cards (#33)."""
        saved = saved_hf_record("quant/gold-ppo", 40, 60, description="A PPO agent that trades gold.")
        huggingface = FakeHuggingFace()
        final = self.run_huggingface([saved], huggingface, skip_search=True)
        self.assertEqual(huggingface.requests, [])
        self.assertEqual(final["AI Models & Datasets"][0]["description"], "A PPO agent that trades gold.")

    def test_likes_that_fall_to_none_are_saved(self):
        """A lookup that finds no likes saves 0, not the saved count (#33)."""
        saved = saved_hf_record("quant/ticks", 26, 1700, is_dataset=True)
        huggingface = FakeHuggingFace(api={"datasets/quant/ticks": hf_item("quant/ticks", 0, 900)})
        ur.save_data(self.run_huggingface([saved], huggingface))
        entry = json.loads(ur.DATA_PATH.read_text(encoding="utf-8"))["AI Models & Datasets"][0]
        self.assertEqual((entry["stargazers_count"], entry["downloads"]), (0, 900))

    def test_refreshed_huggingface_records_are_no_longer_cached(self):
        """A record whose lookup worked is no longer marked as cached; GitHub repos aren't looked up there (#33)."""
        records = [dict(saved_hf_record("quant/found", 5, 0), _cached=True),
                   dict(saved_hf_record("quant/lost", 5, 0), _cached=True),
                   dict(saved_record("quant/repo"), _cached=True)]
        huggingface = FakeHuggingFace(api={"models/quant/found": hf_item("quant/found", 7, 0)})
        with mock.patch.object(ur.requests, "get", huggingface), contextlib.redirect_stderr(io.StringIO()):
            ur.refresh_huggingface_records(records)
        self.assertEqual([record.get("_cached") for record in records], [None, True, True])
        self.assertEqual(huggingface.requests, ["models/quant/found", "models/quant/lost"])


def arxiv_feed(*entries, authors=("A. Author", "B. Author"), summary="An abstract."):
    """An answer from arXiv's API: an Atom feed with an entry for each (id URL, title) pair, each by `authors`."""
    names = "".join(f"<author><name>{name}</name></author>" for name in authors)
    items = "".join(
        f"<entry><id>{id_url}</id><title>{title}</title><published>2017-06-30T08:31:28Z</published>"
        f"<summary>{summary}</summary>{names}</entry>"
        for id_url, title in entries
    )
    return f'<feed xmlns="http://www.w3.org/2005/Atom">{items}</feed>'


class TestSeedLinkLookups(unittest.TestCase):
    """Offline tests for looking up the links found in seed lists (#28)."""

    def setUp(self):
        self.sleeps, self.urls = [], []
        for patcher in (
            mock.patch.object(ur.time, "sleep", self.sleeps.append),
            # Any real network call is a test failure.
            mock.patch.object(ur.requests, "get", side_effect=UnexpectedCall("unexpected HTTP GET")),
        ):
            patcher.start()
            self.addCleanup(patcher.stop)

    def fetch_arxiv(self, ids, *answers):
        """Call fetch_arxiv_papers while arXiv answers each request with the next of `answers`.

        An answer is a feed, or an exception to raise. Returns the papers and the stderr log.
        """
        def get(url, timeout=None):
            self.urls.append(url)
            answer = answers[len(self.urls) - 1]
            if isinstance(answer, Exception):
                raise answer
            response = ur.requests.Response()
            response.status_code = 200
            response._content = answer.encode("utf-8")
            return response

        with mock.patch.object(ur.requests, "get", get), contextlib.redirect_stderr(io.StringIO()) as log:
            papers = ur.fetch_arxiv_papers(ids)
        return papers, log.getvalue()

    def test_arxiv_papers_are_looked_up_fifty_to_a_request_three_seconds_apart(self):
        ids = [f"2401.{n:05d}" for n in range(ur.ARXIV_BATCH_SIZE + 1)]
        papers, _ = self.fetch_arxiv(
            ["12.34"] + ids,  # not an arXiv id, so it isn't sent
            arxiv_feed(("http://arxiv.org/abs/2401.00000v2", "Deep Hedging")),
            arxiv_feed(("http://arxiv.org/abs/2401.00050v1", "Optimal Execution")),
        )
        self.assertEqual(self.urls, [
            f"https://export.arxiv.org/api/query?id_list={','.join(ids[:50])}&max_results=50",
            "https://export.arxiv.org/api/query?id_list=2401.00050&max_results=1",
        ])
        self.assertEqual(self.sleeps, [3.0])
        self.assertEqual(sorted(papers), ["2401.00000", "2401.00050"])
        self.assertEqual(papers["2401.00000"], {
            "type": "paper",
            "source": "arxiv",
            "full_name": "Deep Hedging",
            "html_url": "https://arxiv.org/abs/2401.00000",
            "description": "Authors: A. Author, B. Author. An abstract.",
            "pushed_at": "2017-06-30T00:00:00Z",
            "authors": ["A. Author", "B. Author"],
        })

    def test_arxiv_papers_missing_or_in_a_failed_request_are_left_out(self):
        ids = [f"2401.{n:05d}" for n in range(ur.ARXIV_BATCH_SIZE + 1)]
        papers, log = self.fetch_arxiv(
            ids,
            ur.requests.ConnectionError("connection reset"),
            arxiv_feed(
                ("http://arxiv.org/abs/2401.00050v3", "Optimal Execution"),
                ("http://arxiv.org/abs/2402.00001v1", "A paper that wasn't asked for"),
                ("http://arxiv.org/api/errors#incorrect_id_format_for_1.2", "Error"),
            ),
        )
        self.assertEqual(len(self.urls), 2)
        self.assertEqual(list(papers), ["2401.00050"])
        self.assertIn("Failed arXiv lookup of 50 papers: connection reset", log)

    def test_an_arxiv_papers_entry_gives_its_first_author_year_and_first_sentence(self):
        """The README entry is short, and the saved description keeps every author and the abstract (#35)."""
        papers, _ = self.fetch_arxiv(
            ["2604.00001"],
            arxiv_feed(("http://arxiv.org/abs/2604.00001v1", "Reliability of Trading Agents"),
                       authors=("T. J. Barton", "Chris Constantakis", "Patti Hauseman"),
                       summary="We study reliability in autonomous agents. They trade real capital."),
        )
        paper = papers["2604.00001"]
        self.assertEqual(ur.repo_to_markdown(paper),
                         "- [Reliability of Trading Agents](https://arxiv.org/abs/2604.00001) — "
                         "T. J. Barton et al., 2017. We study reliability in autonomous agents.")
        self.assertEqual(paper["description"], "Authors: T. J. Barton, Chris Constantakis, Patti Hauseman. "
                                               "We study reliability in autonomous agents. They trade real capital.")
        # An entry without a description says so, as other entries do.
        self.assertEqual(ur.repo_to_markdown({"type": "paper", "full_name": "A Paper", "html_url": paper["html_url"]}),
                         "- [A Paper](https://arxiv.org/abs/2604.00001) — No description provided.")


class TestReadingSeedLists(unittest.TestCase):
    """Offline tests for reading a seed list's README (#56)."""

    def setUp(self):
        self.sleeps = []
        for patcher in (
            mock.patch.object(ur.time, "sleep", self.sleeps.append),
            # Any real network call is a test failure.
            mock.patch.object(ur.requests, "get", side_effect=UnexpectedCall("unexpected HTTP GET")),
        ):
            patcher.start()
            self.addCleanup(patcher.stop)

    def read_readme(self, response):
        """Call fetch_readme_text while GitHub answers with `response`. Returns the text, the requests, and the log."""
        requests_made = []

        def get(url, headers=None, timeout=None):
            requests_made.append((url, headers))
            return response

        with mock.patch.object(ur.requests, "get", get), contextlib.redirect_stderr(io.StringIO()) as log:
            text = ur.fetch_readme_text("owner", "list", {"Authorization": "Bearer test-token"})
        return text, requests_made, log.getvalue()

    def test_readme_is_read_whatever_its_file_is_called(self):
        readme = "# 量化交易 A list\n- [Engine](https://github.com/new/engine): backtesting\n"
        encoded = base64.b64encode(readme.encode("utf-8")).decode("ascii")
        # GitHub breaks the base64 content into lines of 60 characters.
        content = "".join(encoded[i:i + 60] + "\n" for i in range(0, len(encoded), 60))
        text, requests_made, log = self.read_readme(
            api_response(200, {"name": "Readme.md", "path": "Readme.md", "encoding": "base64", "content": content})
        )
        self.assertEqual(text, readme)
        self.assertEqual(requests_made, [("https://api.github.com/repos/owner/list/readme",
                                          {"Authorization": "Bearer test-token"})])
        self.assertEqual(log, "")

    def test_unreadable_readme_is_reported(self):
        for label, response, reason in (
            ("no README", api_response(404, {"message": "Not Found"}), "GitHub API error 404"),
            ("over 1 MB", api_response(200, {"name": "README.md", "encoding": "none", "content": ""}),
             "content isn't base64 (encoding 'none')"),
        ):
            with self.subTest(label):
                text, _, log = self.read_readme(response)
                self.assertEqual(text, "")
                self.assertIn(f"Failed README: owner/list — {reason}", log)
        self.assertEqual(self.sleeps, [])


class TestLinksInSeedLists(unittest.TestCase):
    """Offline tests for the links read from a seed list's README (#36)."""

    def ids(self, markdown, link_type):
        """The ids of the links of one type that extract_links() finds in `markdown`."""
        return {link_id for kind, _, link_id in ur.extract_links(markdown) if kind == link_type}

    def test_each_link_is_listed_once_in_a_fixed_order(self):
        """GitHub's links, then arXiv's, then Hugging Face's datasets and models, each once and in the order the README
        has them. The seed pass lists the repos in this order, which exactly tied repos keep in their section: not the
        order of a set, which changes with Python's hash seed (#44)."""
        markdown = ("- [Z](https://github.com/zz/last) and [A](https://github.com/aa/first)\n"
                    "- [M](https://huggingface.co/quant/model) and [P](https://arxiv.org/abs/2106.01345)\n"
                    "- [Z again](https://github.com/zz/last), [D](https://huggingface.co/datasets/quant/ticks)\n"
                    "- [B](https://github.com/bb/middle) and [Q](https://arxiv.org/abs/1706.10059)\n")
        self.assertEqual([(kind, link_id) for kind, _, link_id in ur.extract_links(markdown)], [
            ("github", "zz/last"), ("github", "aa/first"), ("github", "bb/middle"), ("arxiv", "2106.01345"),
            ("arxiv", "1706.10059"), ("huggingface_dataset", "quant/ticks"), ("huggingface", "quant/model")])

    def test_arxiv_papers_are_found_by_any_of_their_pages(self):
        markdown = (
            "- [A](https://arxiv.org/abs/1706.10059) and [its PDF](https://arxiv.org/pdf/1706.10059v2)\n"
            "- [B](https://arxiv.org/pdf/2106.01345v2.pdf), [C](http://www.arxiv.org/abs/2311.00045)\n"
            "- [D](https://arxiv.org/html/2602.19919v1), and a mistyped id: https://arxiv.org/abs/1801.123456\n"
            "- [E](https://arxiv.org/abs/0907.4290), an id from before 2015, with four digits after the dot\n"
            "- Not papers: https://arxiv.org/list/q-fin/recent, https://arxiv.org/archive/q-fin\n"
        )
        self.assertEqual(self.ids(markdown, "arxiv"),
                         {"1706.10059", "2106.01345", "2311.00045", "2602.19919", "0907.4290"})

    def test_github_links_are_read_as_repos(self):
        markdown = (
            "- [Engine](https://github.com/Owner/Engine): backtesting. See https://github.com/owner/tool.\n"
            "- [Clone](https://github.com/owner/lib.git), [profile](https://github.com/owner/.github)\n"
            "- [Agents](https://github.com/owner/agents_/tree/main)\n"
            "- Not repos: https://github.com/features/codespaces, https://github.com/sponsors/someone,\n"
            "  https://github.com/Topics/trading, https://github.com/orgs/team/projects/1,\n"
            "  https://github.com/owner/...\n"
        )
        self.assertEqual(self.ids(markdown, "github"),
                         {"Owner/Engine", "owner/tool", "owner/lib", "owner/.github", "owner/agents_"})

    def test_hugging_face_ids_end_with_the_name(self):
        markdown = (
            "- [Model](https://huggingface.co/org/model), [data](https://huggingface.co/datasets/org/data)\n"
            "- See https://huggingface.co/org/other. And [usage](https://huggingface.co/org/model-2?library=x#use)\n"
            "- Not models: https://huggingface.co/docs/hub, https://huggingface.co/spaces/org/app\n"
        )
        self.assertEqual(self.ids(markdown, "huggingface"), {"org/model", "org/other", "org/model-2"})
        self.assertEqual(self.ids(markdown, "huggingface_dataset"), {"org/data"})


class TestTheFakes(unittest.TestCase):
    """The fakes of GitHub's and Hugging Face's APIs fail the test on a request they don't serve, also one the code
    under test would catch: a TypeError for an argument a fake doesn't take is caught as a failed lookup (#44)."""

    def test_the_fake_of_githubs_lookups_by_id_fails_the_test_on_any_other_request(self):
        with mock.patch.object(ur.requests, "get", FakeRestById({})), contextlib.redirect_stderr(io.StringIO()):
            for case, call in (("a Hugging Face lookup", lambda: ur.fetch_huggingface_metadata("org/model")),
                               ("a Hugging Face search", lambda: ur.fetch_huggingface_search("options pricing")),
                               ("a Scholar search", lambda: ur.fetch_serpapi_scholar("options pricing", "key"))):
                with self.subTest(case), self.assertRaises(UnexpectedCall):
                    call()

    def test_the_fake_of_hugging_face_fails_the_test_on_a_github_request(self):
        headers = {"Authorization": "Bearer test-token"}
        with mock.patch.object(ur.requests, "get", FakeHuggingFace()), contextlib.redirect_stderr(io.StringIO()):
            for case, call in (("a lookup by name", lambda: gm.fetch_repo_metadata("owner", "repo", headers)),
                               ("a lookup by id", lambda: gm.fetch_repo_by_id(1, headers))):
                with self.subTest(case), self.assertRaises(UnexpectedCall):
                    call()


class TestUnusableDataFiles(unittest.TestCase):
    """A data file that exists but can't be used stops the run before anything is written (#47)."""

    def setUp(self):
        tmp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(tmp_dir.cleanup)
        self.tmp = Path(tmp_dir.name)
        self.files = {
            "README_PATH": self.tmp / "README.md",
            "LANGUAGES_PATH": self.tmp / "LANGUAGES.md",
            "DATA_PATH": self.tmp / "github_repos.json",
            "CANDIDATES_JSON_PATH": self.tmp / "candidates_to_review.json",
            "CANDIDATES_MD_PATH": self.tmp / "candidates_to_review.md",
            "CURATED_MAPPINGS_PATH": self.tmp / "curated_mappings.json",
            "SEED_SOURCES_PATH": self.tmp / "seed_sources.txt",
            "ENGINES_PATH": self.tmp / "backtesting_engines.json",
        }
        for patcher in (
            *(mock.patch.object(ur, name, path) for name, path in self.files.items()),
            mock.patch.object(ur, "DATA_DIR", self.tmp),
            mock.patch.object(sys, "argv", ["update_readme.py", "--skip-search"]),
            # No token, so the run looks nothing up; any network call fails the test.
            mock.patch.object(ur, "github_headers", lambda: {}),
            mock.patch.object(ur, "fetch_repo_metadata", side_effect=UnexpectedCall("unexpected REST lookup")),
            mock.patch.object(ur.requests, "get", side_effect=UnexpectedCall("unexpected HTTP GET")),
            mock.patch.object(ur.requests, "post", side_effect=UnexpectedCall("unexpected HTTP POST")),
        ):
            patcher.start()
            self.addCleanup(patcher.stop)

    def write_files(self):
        """Write the README and data files a previous run would have left."""
        self.files["README_PATH"].write_text("# README from the previous run\n", encoding="utf-8")
        self.files["DATA_PATH"].write_text(json.dumps({"Backtesting": [saved_record("owner/engine")]}, indent=2),
                                           encoding="utf-8")
        self.files["CANDIDATES_JSON_PATH"].write_text(json.dumps([saved_record("owner/new-engine")], indent=2),
                                                      encoding="utf-8")
        self.files["CANDIDATES_MD_PATH"].write_text("# Candidates from the previous run\n", encoding="utf-8")
        self.files["CURATED_MAPPINGS_PATH"].write_text(json.dumps({"owner/engine": {"category": "Backtesting"}}),
                                                       encoding="utf-8")
        self.files["SEED_SOURCES_PATH"].write_text("", encoding="utf-8")
        self.files["ENGINES_PATH"].write_text(json.dumps([engine_entry("owner/engine")], indent=2), encoding="utf-8")

    def snapshot(self):
        return {path.name: path.read_bytes() for path in self.tmp.iterdir()}

    def test_a_data_file_that_cant_be_used_stops_the_run_before_anything_is_written(self):
        def cut_short(data):
            return data[: len(data) // 2]

        # Each case: what breaks the file, and a pattern for the problem the annotation must report.
        parse_error = r"line \d+ column \d+"  # where parsing failed, which tells someone where to fix the file
        not_records = "expected a list of records"
        not_a_mapping = "expected a mapping"
        saved_file_cases = [
            ("cut short", cut_short, parse_error),
            ("empty", lambda data: b"", parse_error),
            ("UTF-16, not UTF-8", lambda data: data.decode("utf-8").encode("utf-16"), "can't decode"),
            ("a string, not records", lambda data: b'"not a mapping"', not_records),
            ("a category holding null, not a list", lambda data: b'{"Backtesting": null}', not_records),
            ("a list holding a name, not a record", lambda data: b'{"Backtesting": ["owner/engine"]}', not_records),
        ]
        cases = [
            *(("DATA_PATH", *case) for case in saved_file_cases),
            *(("CANDIDATES_JSON_PATH", *case) for case in saved_file_cases),
            ("CURATED_MAPPINGS_PATH", "cut short", cut_short, parse_error),
            ("CURATED_MAPPINGS_PATH", "a list, not a mapping", lambda data: b'["owner/engine"]', not_a_mapping),
            ("CURATED_MAPPINGS_PATH", "a string, not a mapping", lambda data: b'"owner/engine"', not_a_mapping),
            ("ENGINES_PATH", "cut short", cut_short, parse_error),
            ("ENGINES_PATH", "a mapping, not a list", lambda data: b'{"engines": []}', "expected a list of engines"),
            ("ENGINES_PATH", "an approach #15 doesn't name", lambda data: data.replace(b"Event-driven", b"Vectorised"),
             "owner/engine's approach is 'Vectorised', not one of"),
        ]
        for name, label, corrupt, problem in cases:
            with self.subTest(file=name, case=label):
                self.write_files()
                path = self.files[name]
                path.write_bytes(corrupt(path.read_bytes()))
                before = self.snapshot()
                with (
                    contextlib.redirect_stderr(io.StringIO()) as log,
                    contextlib.redirect_stdout(io.StringIO()),
                    self.assertRaises(RuntimeError),
                ):
                    ur.main()
                # The annotation starts a line, as GitHub requires, and names the file and what is wrong with it.
                self.assertRegex(log.getvalue(), rf"(?m)^::error::Can't use {re.escape(str(path))}: .*{problem}")
                self.assertEqual(self.snapshot(), before, "the run should stop before writing anything")

    def test_a_path_that_cant_be_read_stops_the_run(self):
        # A directory stands in for a file the run isn't allowed to read.
        with contextlib.redirect_stderr(io.StringIO()) as log, self.assertRaises(RuntimeError):
            ur.load_saved_records(self.tmp)
        self.assertIn(f"::error::Can't use {self.tmp}: ", log.getvalue())

    def test_files_from_a_previous_run_load(self):
        self.write_files()
        with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
            ur.main()
        saved = json.loads(self.files["DATA_PATH"].read_text(encoding="utf-8"))
        candidates = json.loads(self.files["CANDIDATES_JSON_PATH"].read_text(encoding="utf-8"))
        names = {record["full_name"] for records in [*saved.values(), candidates] for record in records}
        self.assertEqual(names, {"owner/engine", "owner/new-engine"})

    def test_a_first_run_starts_without_files(self):
        with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
            ur.main()
        saved = json.loads(self.files["DATA_PATH"].read_text(encoding="utf-8"))
        self.assertEqual([record for records in saved.values() for record in records], [])
        self.assertEqual(json.loads(self.files["CANDIDATES_JSON_PATH"].read_text(encoding="utf-8")), [])
        self.assertTrue(self.files["README_PATH"].exists())

    def test_the_daily_job_commits_every_file_a_run_writes(self):
        """The daily job commits each file a first run writes, and CONTRIBUTING.md names each as a file not to edit. A
        file the job didn't commit would never be published: without the language page, new in #15, the README's
        badges would lead to no page."""
        with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()):
            ur.main()
        written = sorted(REPO_FILES[name].relative_to(ur.REPO_ROOT).as_posix()
                         for name, path in self.files.items() if path.exists())
        self.assertIn("LANGUAGES.md", written)
        workflow = (ur.REPO_ROOT / ".github" / "workflows" / "update-readme.yml").read_text(encoding="utf-8")
        added = re.search(r"git add ((?:.*\\\n)*.*)", workflow).group(1).replace("\\\n", " ").split()
        self.assertEqual(sorted(added), written)
        guide = (ur.REPO_ROOT / "CONTRIBUTING.md").read_text(encoding="utf-8")
        not_to_edit = guide.split("## Files not to edit\n", 1)[1].split("\n## ", 1)[0]
        self.assertEqual([name for name in written if f"`{name}`" not in not_to_edit], [])

    def test_the_run_writes_the_language_page_with_the_readme(self):
        """The run writes LANGUAGES.md with the README, for the repos the README lists: the Rust repo under Backtesting,
        but not the candidate in Python, which the README doesn't list. The README's Rust badge leads to the page
        (#15)."""
        grouped = {"Backtesting": [saved_record("owner/engine", language="Rust")],
                   "Candidates to Review": [saved_record("owner/new-engine", language="Python")]}
        with (
            mock.patch.object(ur, "collect_repositories", return_value=grouped),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            ur.main()
        readme = self.files["README_PATH"].read_text(encoding="utf-8")
        page = self.files["LANGUAGES_PATH"].read_text(encoding="utf-8")
        self.assertIn("**Repos by language:** [`Rust`](LANGUAGES.md#rust) 1 · [all languages](LANGUAGES.md)", readme)
        self.assertIn("\n## Rust\n\n- [owner/engine](https://github.com/owner/engine) — ", page)
        self.assertIn("listed in [Backtesting](README.md#backtesting)", page)
        self.assertNotIn("owner/new-engine", page)

    def test_the_run_reads_the_engines_first_and_opens_backtesting_with_their_table(self):
        """The run reads data/backtesting_engines.json before its searches, so a file it can't use stops it before
        they start, and the README's Backtesting section opens with the table of the engines it lists (#15)."""
        self.write_files()
        grouped = {"Backtesting": [saved_record("owner/engine")]}
        steps = []
        load_engines = ur.load_engines
        with (
            mock.patch.object(ur, "load_engines", side_effect=lambda: steps.append("engines") or load_engines()),
            mock.patch.object(ur, "collect_repositories",
                              side_effect=lambda **_: steps.append("searches") or grouped),
            contextlib.redirect_stdout(io.StringIO()),
        ):
            ur.main()
        self.assertEqual(steps, ["engines", "searches"])
        readme = self.files["README_PATH"].read_text(encoding="utf-8")
        self.assertIn(f"\n### Backtesting\n\n{et.INTRO}\n\n{et.HEADER}\n{et.ALIGNMENT}\n"
                      "| [owner/engine](https://github.com/owner/engine) | "
                      "[Event-driven](https://example.com/engine) | ", readme)

    def test_the_run_keeps_the_row_of_an_engine_github_renamed(self):
        """GitHub renamed the engine's repo. The run lists it under its new name, found by its curated id (#44), and
        the engines table finds it by the same id, so it keeps its row (#15)."""
        self.write_files()
        self.files["CURATED_MAPPINGS_PATH"].write_text(
            json.dumps({"owner/engine": {"category": "Backtesting", "id": 4242}}), encoding="utf-8")
        grouped = {"Backtesting": [saved_record("new-owner/engine", id=4242)]}
        with (
            mock.patch.object(ur, "collect_repositories", return_value=grouped),
            contextlib.redirect_stdout(io.StringIO()),
            contextlib.redirect_stderr(io.StringIO()) as log,
        ):
            ur.main()
        readme = self.files["README_PATH"].read_text(encoding="utf-8")
        self.assertIn(f"{et.ALIGNMENT}\n| [new-owner/engine](https://github.com/new-owner/engine) | ", readme)
        self.assertNotIn("engines table", log.getvalue())


class TestScholarSearch(unittest.TestCase):
    """Offline tests for Google Scholar searches through SerpApi (#32)."""

    # URL encoding changes this key: its /, + and = become %2F, %2B and %3D.
    KEY = "k3y/with+chars="

    def search_log(self, get):
        """Search Scholar while requests.get is `get`, and return what the search logged."""
        with mock.patch.object(ur.requests, "get", get), contextlib.redirect_stderr(io.StringIO()) as log:
            self.assertEqual(ur.fetch_serpapi_scholar("Ethereum MEV", self.KEY), [])
        return log.getvalue()

    def test_failed_searches_are_logged_without_the_key(self):
        """The key is sent, but a failed search's log shows *** in its place, URL-encoded or not. An error page
        is cut to 200 characters after the key is hidden."""
        def unreachable(url, params=None, timeout=None):
            self.assertEqual(params["api_key"], self.KEY)
            # When the connection fails, requests' message quotes the request's URL, key and all.
            path = ur.requests.Request("GET", url, params=params).prepare().path_url
            raise ur.requests.ConnectionError(
                f"HTTPSConnectionPool(host='serpapi.com', port=443): Max retries exceeded with url: {path}")

        def error_page(url, params=None, timeout=None):
            self.assertEqual(params["api_key"], self.KEY)
            response = ur.requests.Response()
            response.status_code = 500
            # The key starts 5 characters before the log's 200-character cut, so hiding it only after
            # the cut would leave its start showing. With the key hidden, the page still runs past the cut.
            response._content = ("." * 195 + self.KEY + "." * 10).encode("utf-8")
            return response

        log = self.search_log(unreachable)
        self.assertIn("&api_key=***&num=5", log)
        self.assertNotIn("k3y", log)

        log = self.search_log(error_page)
        self.assertIn("SerpApi Error 500: " + "." * 195 + "***..\n", log)  # cut at 200 characters
        self.assertNotIn("k3y", log)


class TestHuggingFaceCards(unittest.TestCase):
    """Offline tests for describing a Hugging Face model or dataset by its card (#33)."""

    def test_summary_is_the_first_paragraph_of_prose(self):
        card = "\n".join([
            "---",
            "license: mit",
            "tags:",
            "- finance",
            "---",
            "<!-- Provide a quick summary of what the model is,",
            "in a comment over two lines. -->",
            "# 🤖 Gold Trader, a PPO agent for trading gold",
            "",
            '<h1 align="center">Gold Trader, a PPO agent for trading gold</h1>',
            "[![CI](https://img.shields.io/badge/ci-passing-green)](https://ci.example) [Code](https://github.com/u/r)",
            "",
            "> Research use only, and not investment advice of any kind.",
            "- **Type**: a PPO agent trained on fifteen minute gold bars",
            "1. Install the requirements, then run the training script",
            "| Metric | Value of the metric on the test set |",
            "    python train.py --episodes 1000 --symbol XAUUSD --bars 15m",
            "```python",
            "This line is code, and not a description of the model.",
            "```",
            "",
            "~~~",
            "This line is code too, in a fence of tildes.",
            "~~~",
            "",
            "Gold Trader, an agent for trading gold",
            "======================================",
            "***",
            "A **PPO** agent for __trading__ <b>[XAUUSD](https://en.wikipedia.org/wiki/Gold_as_an_investment)</b> on",
            "`15-minute` bars. ![chart](chart.png)",
            "",
            "A second paragraph, which isn't used.",
        ])
        self.assertEqual(ur.card_summary(card), "A PPO agent for trading XAUUSD on 15-minute bars.")

    def test_tags_and_links_written_with_entities_are_removed_too(self):
        """clean_text() decodes entities for the README, so a tag or link a card writes with them would come back
        there as a live one. A < that starts no tag is text (#33)."""
        card = ("Prices options &lt;img src=x onerror=alert(1)&gt;with &amp;lt;b&amp;gt;boosted&amp;lt;/b&amp;gt; "
                "trees &#91;from the paper&#93;(https://example.com), if p < 0.05 and accuracy > 90%.")
        summary = ur.card_summary(card)
        self.assertEqual(summary, "Prices options with boosted trees from the paper, if p < 0.05 and accuracy > 90%.")
        self.assertEqual(ur.clean_text(summary), summary)  # nothing is left for the README to decode
        # Prose isn't encoded three times over.
        deep = "Prices options with boosted &amp;amp;amp;lt;b&amp;amp;amp;gt;trees, daily."
        self.assertEqual(ur.card_summary(deep), "")

    def test_a_paragraph_leading_into_a_list_keeps_its_full_sentences(self):
        card = "\n".join([
            # A second YAML header, which the card shows as text.
            "license: apache-2.0",
            "pretty_name: Algorithmic Trading Strategies Collection",
            "tags:",
            "  - finance",
            "",
            "This model is a fine-tuned version of distilroberta-base on financial news.",
            "It achieves the following results on the evaluation set:",
            "- Accuracy: 0.98",
        ])
        self.assertEqual(ur.card_summary(card),
                         "This model is a fine-tuned version of distilroberta-base on financial news.")

    def test_template_text_and_short_paragraphs_are_skipped(self):
        card = "\n\n".join([
            "More information is needed here",
            "This is the model card of a 🤗 transformers model that has been pushed on the Hub. "
            "This model card has been automatically generated.",
            "This dataset card aims to be a base template for new datasets. It has been generated using a template.",
            "Daily order book snapshots for 32 US equities, from 2020 to 2024.",
        ])
        self.assertEqual(ur.card_summary(card), "Daily order book snapshots for 32 US equities, from 2020 to 2024.")

    def test_a_long_summary_is_cut_at_a_word(self):
        summary = ur.card_summary(" ".join(["quant"] * 100))
        self.assertEqual(summary, " ".join(["quant"] * 49) + "...")
        self.assertLessEqual(len(summary), 300)

    def test_fetching_a_card(self):
        """A card that isn't there, or can't be read without signing in, has no summary. A request that fails
        gives None, so the saved description is kept."""
        huggingface = FakeHuggingFace(cards={"quant/model": "A PPO agent that trades gold on 15-minute bars.",
                                             "datasets/quant/gated": 401, "quant/busy": 503,
                                             "quant/tables": "# Results\n\n| Metric | Value |\n"})
        with mock.patch.object(ur.requests, "get", huggingface), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(ur.fetch_huggingface_card_summary("quant/model"),
                             "A PPO agent that trades gold on 15-minute bars.")
            self.assertEqual(ur.fetch_huggingface_card_summary("quant/gated", is_dataset=True), "")
            self.assertEqual(ur.fetch_huggingface_card_summary("quant/missing"), "")
            self.assertIsNone(ur.fetch_huggingface_card_summary("quant/busy"))
            # A card that's there but has no prose replaces the saved description, which may be an old run's task.
            self.assertEqual(ur.fetch_huggingface_card_summary("quant/tables"), "")
        self.assertEqual(huggingface.requests,
                         ["quant/model", "datasets/quant/gated", "quant/missing", "quant/busy", "quant/tables"])
        failure = ur.requests.ConnectionError("connection reset")
        with mock.patch.object(ur.requests, "get", side_effect=failure), contextlib.redirect_stderr(io.StringIO()):
            self.assertIsNone(ur.fetch_huggingface_card_summary("quant/model"))

    def test_only_the_start_of_a_long_card_is_read(self):
        """A card's prose past its first 32,768 characters isn't read: the time to parse a card grows with the
        square of its size (#33)."""
        card = "| a | b |\n" * 4000 + "\nPrices European options by boosting trees, daily.\n"
        huggingface = FakeHuggingFace(cards={"quant/long": card})
        with mock.patch.object(ur.requests, "get", huggingface), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(ur.fetch_huggingface_card_summary("quant/long"), "")

    def test_a_long_yaml_header_isnt_counted_in_the_start_that_is_read(self):
        """A dataset card's YAML header lists every column, so it can run past the 32,768 characters read (#33)."""
        columns = "".join(f"    - name: factor_{i:03d}\n      dtype: float64\n" for i in range(800))
        card = ("---\ndataset_info:\n  features:\n" + columns
                + "---\n\nDaily values of 800 equity factors for US stocks.\n")
        huggingface = FakeHuggingFace(cards={"datasets/quant/factors": card})
        with mock.patch.object(ur.requests, "get", huggingface), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(ur.fetch_huggingface_card_summary("quant/factors", is_dataset=True),
                             "Daily values of 800 equity factors for US stocks.")

    def test_a_card_without_prose_has_no_summary(self):
        self.assertEqual(ur.card_summary(""), "")
        self.assertEqual(ur.card_summary("---\nlicense: mit\n---\n# Title\n\n| a | b |\n"), "")
        # A YAML header that isn't closed is all header.
        self.assertEqual(ur.card_summary("---\nlicense: mit\nA model for pricing European options by boosting.\n"), "")
        # A byte order mark and Windows line ends don't hide the header, which may have blank lines.
        card = "\ufeff---\r\nlicense: mit\r\npretty_name: Pricing options by boosting trees\r\n\r\n---\r\n"
        self.assertEqual(ur.card_summary(card + "Prices European options by boosting trees.\r\n"),
                         "Prices European options by boosting trees.")


class TestRunningTheScript(unittest.TestCase):
    """Offline tests of how the script runs: as the daily workflow runs it (#45), and from any folder, with its keys
    read only when it needs one (#37)."""

    def test_the_script_runs_as_the_workflow_runs_it(self):
        """`python scripts/update_readme.py` puts the script's folder on the import path, not the repo root, and the
        file puts the root there itself to import scripts.github_metadata. These tests put the root there before they
        import anything, so only a run of the script can show that it works. -E ignores a PYTHONPATH that may hold
        the root already, and -B keeps the run from writing bytecode next to the scripts. It runs in an empty folder,
        as the script finds its files from its own location (#37). With --help it stops before it reads any data,
        asks anything or needs a key, so it reads no api_keys.json."""
        with tempfile.TemporaryDirectory() as tmp:
            done = subprocess.run([sys.executable, "-B", "-E", str(_repo_root / "scripts" / "update_readme.py"),
                                   "--help"], cwd=tmp, capture_output=True, text=True, timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("usage: update_readme.py", done.stdout)

    def test_the_run_uses_the_repo_files_from_any_folder(self):
        """The run reads and writes the repo's README.md, data files and api_keys.json whatever folder it starts in.
        Started in scripts/, it used to run without its saved data, curated mappings or keys, and write a new
        README.md and data/ there (#37)."""
        paths = {name: value for name, value in vars(ur).items()
                 if name.endswith(("_PATH", "_DIR")) and isinstance(value, Path)}
        self.assertLessEqual({"README_PATH", "DATA_DIR", "SEED_SOURCES_PATH", "CONFIG_PATH"}, set(paths))
        mappings = ur.load_curated_mappings()
        cwd = Path.cwd()
        with tempfile.TemporaryDirectory() as folder:
            os.chdir(folder)
            try:
                outside = sorted(name for name, path in paths.items() if not path.resolve().is_relative_to(_repo_root))
                mappings_from_folder = ur.load_curated_mappings()
            finally:
                os.chdir(cwd)
        self.assertEqual(outside, [])
        self.assertEqual(mappings_from_folder, mappings)

    def test_a_key_in_the_environment_wins_over_api_keys_json(self):
        """get_api_key() gives the key in the environment, or else the one in api_keys.json, which it reads when it
        first needs a key (#37)."""
        name = "AWESOME_QUANT_TEST_KEY"
        ur.load_config.cache_clear()
        self.addCleanup(ur.load_config.cache_clear)
        with tempfile.TemporaryDirectory() as folder, mock.patch.dict(os.environ):
            config = Path(folder) / "api_keys.json"
            config.write_text(json.dumps({name: "from api_keys.json"}), encoding="utf-8")
            os.environ.pop(name, None)
            with mock.patch.object(ur, "CONFIG_PATH", config):
                self.assertEqual(ur.get_api_key(name), "from api_keys.json")
                os.environ[name] = "from the environment"
                self.assertEqual(ur.get_api_key(name), "from the environment")

    def test_importing_reads_no_api_keys(self):
        """Importing update_readme.py reads no api_keys.json, as nothing looks up a key at import (#37). So importing
        it here reads no keys, and nor does a run with --help. The import runs without GITHUB_TOKEN and SERPAPI_KEY
        in its environment: a key looked up at import would be found there without reading the file, and this test
        wouldn't see it."""
        code = ("import sys; sys.path.insert(0, sys.argv[1]); import scripts.update_readme as ur; "
                "print(ur.load_config.cache_info().misses)")
        env = {name: value for name, value in os.environ.items() if name not in ("GITHUB_TOKEN", "SERPAPI_KEY")}
        with tempfile.TemporaryDirectory() as tmp:
            done = subprocess.run([sys.executable, "-B", "-E", "-c", code, str(_repo_root)], cwd=tmp, env=env,
                                  capture_output=True, text=True, timeout=60)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(done.stdout.strip(), "0")


if __name__ == "__main__":
    unittest.main()
