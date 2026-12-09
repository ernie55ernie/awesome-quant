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
9. Sections are cut to CATEGORY_LIMIT by score (research papers to 50, Source Lists to 40), Candidates to
   Review isn't cut, and curated repos and seed lists are never cut from a full section (#30, #51).
10. Saved GitHub metadata is refreshed each run (saved candidates included): renames are followed,
    deleted repos are dropped, failed lookups keep the saved data, and a refresh where every lookup
    fails, or too many repos come back not found, stops the run (#24).
11. Each repository appears once across all categories, matched by GitHub id across renames, and
    seed lists always stay in Source Lists (#25).
12. A repo curated under an old name keeps its curated category on every run after a rename,
    with or without a token.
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
    pass looks up the ones that aren't saved, even when no list links them (#58).
22. data/pinned_papers.txt names each pinned paper once, by an arXiv id (#58).
23. A failed Google Scholar search is logged with the SerpApi key hidden, as given and as URL-encoded, and
    an error page is cut to 200 characters after the key is hidden (#32).
24. Each run's Google Scholar results replace the last run's, 10 at most, each keyword's best first. Links
    already listed, and results without a link, are skipped. They're saved with the date they were found,
    stay while later searches find nothing, and are dropped 30 days after they were found. A pinned or
    linked paper saved as a Scholar result is looked up and listed as an arXiv paper in its place, so
    replacing the Scholar results doesn't drop it (#32).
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
28. The repos the TCA searches find pass the domain check and are filed under TCA, and tcapy and ArcticDB are
    curated. Every section with searches has a rule (#67). ArcticDB's topics now pass the domain check, but no
    rule files it (#70).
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
"""

import base64
import contextlib
import io
import json
import re
import sys
import tempfile
import time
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

import scripts.update_readme as ur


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
        commits (#44)."""
        saved_ids = {}
        for path in (ur.DATA_PATH, ur.CANDIDATES_JSON_PATH):
            for record in ur.load_saved_records(path):
                if ur.github_id_key(record):
                    saved_ids[record["full_name"].strip().lower()] = record["id"]
        wrong = {name: {"curated": repo_id, "saved": saved_ids[name]} for name, repo_id in self.curated_ids.items()
                 if name in saved_ids and saved_ids[name] != repo_id}
        self.assertEqual(wrong, {})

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

    def test_words_joined_by_underscores_count_for_the_domain_check(self):
        """The domain check reads "_" as a space, as the section rules do, so it doesn't drop a repo whose only
        finance term is joined to others by "_", in its name or its description. It has to be a space, not just a
        word break, since two-word keywords like "order book" have one. The searches tried for #69 found the first
        four. The curated lookup keeps the real name, "_" and all (#73)."""
        found = [
            ("0burak/imperial_hft", None),
            ("Lumiwealth/quantstats_lumi", None),
            ("BATCHSURE/Pension_Portfolio_Optimization_Black_Litterman_and_Optimal_Execution", None),
            ("scrapehero/nasdaq_finance", "A Nasdaq.com web scraper"),
            ("dev/loaders", "Loads stock_prices into pandas"),
            ("dev/limit_order_book", None),
        ]
        for full_name, description in found:
            with self.subTest(repo=full_name):
                self.assertTrue(ur.is_domain_relevant({"full_name": full_name, "description": description}))

        unrelated = {"full_name": "dev/json_parser", "description": None}
        self.assertFalse(ur.is_domain_relevant(unrelated))
        self.assertTrue(ur.is_domain_relevant(unrelated, {"dev/json_parser": "Utilities"}))

    def test_the_domain_check_reads_topics_that_name_finance(self):
        """A repo whose name and description have no finance word passes if one of its topics has one, read with
        "-" as a space, as the section rules read topics. An awesome list passes that way too. A topic counts if
        any of its finance words isn't too broad, even after one that is, as in "finance-market-trading", a topic
        of the saved record yuriak/RLQuant. It doesn't count when all of them are too broad: "finance" among a
        general tool's fields, Redis's "message-broker", and "econometrics" and "causal-inference" on a research
        template. The searches and seed lists found the other six repos on 2026-12-09 (#70)."""
        def repo(full_name, description, topics):
            return {"full_name": full_name, "description": description, "topics": topics}

        passes = [
            repo("lballabio/QuantLib", "The QuantLib C++ library", ["quantitative-finance"]),
            repo("daniel-m-campos/fixed-income", "Basic package for fitting yield-curves and other things.",
                 ["finance", "fixed-income", "python-3-6"]),
            repo("mourarthur/awesome-credit-modeling",
                 "A collection of awesome papers, articles and various resources on credit and credit risk modeling",
                 ["awesome", "awesome-list", "credit-modeling", "credit-scoring", "financial-machine-learning",
                  "reject-inference", "sample-selection"]),
        ]
        for found in passes:
            with self.subTest(repo=found["full_name"]):
                self.assertTrue(ur.is_domain_relevant(found))
                self.assertFalse(ur.is_domain_relevant(dict(found, topics=[])))

        # RLQuant's description would let it in by itself, so the case keeps only the topic, whose first finance
        # word, "finance", is too broad
        rlquant = repo("yuriak/RLQuant", None, ["finance-market-trading"])
        with self.subTest(repo=rlquant["full_name"]):
            self.assertTrue(ur.is_domain_relevant(rlquant))
            self.assertFalse(ur.is_domain_relevant(dict(rlquant, topics=[])))

        too_broad = [
            repo("redis/redis",
                 "For developers, who are building real-time data-driven applications, Redis is the preferred, "
                 "fastest, and most feature-rich cache, data structure server, and document and vector query engine.",
                 ["database", "key-value", "nosql", "redis", "caching", "distributed-systems", "open-source",
                  "real-time", "time-series", "cache", "in-memory", "in-memory-database", "key-value-store",
                  "message-broker", "no-sql", "message-queue", "realtime", "vector-search", "vector-databases",
                  "json"]),
            repo("plotly/dash", "Data Apps & Dashboards for Python. No JavaScript Required.",
                 ["dash", "plotly", "data-visualization", "data-science", "gui-framework", "flask", "react", "python",
                  "finance", "bioinformatics", "technical-computing", "charting", "plotly-dash", "web-app",
                  "productivity", "jupyter", "ai", "dashboards"]),
            repo("pedrohcgs/claude-code-my-workflow",
                 "A ready-to-fork Claude Code template for academic research — papers, data analysis (R, Stata, "
                 "Python), slides and teaching — with multi-agent review, enforced quality gates and replication "
                 "protocols. Codex and Antigravity can use it too.",
                 ["academic-writing", "agent-skills", "causal-inference", "claude-code", "claude-code-skills", "codex",
                  "econometrics", "economics", "latex", "quarto", "reproducible-research", "research-workflow",
                  "stata"]),
        ]
        for found in too_broad:
            with self.subTest(repo=found["full_name"]):
                self.assertFalse(ur.is_domain_relevant(found))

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

    def test_huggingface_entry_without_a_date_scores_as_old(self):
        """A Hugging Face entry without a date gets no recency score, not the full one (#33)."""
        undated = {"type": "huggingface", "source": "huggingface", "stargazers_count": 10, "downloads": 1000}
        self.assertEqual(ur.repo_score(undated), 1000 * 0.1 + 10 * 2.0)
        self.assertGreater(ur.repo_score(dict(undated, pushed_at=RECENT_PUSH)), ur.repo_score(undated) + 190)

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
        """Candidates to Review isn't cut; research papers are cut to 50, Source Lists to 40 (#51), other
        sections to CATEGORY_LIMIT."""
        grouped = {
            "Candidates to Review": section((f"user/cand{i}", 100 + i) for i in range(35)),
            "Research Papers & Articles": section((f"user/paper{i}", 100 + i) for i in range(60)),
            "Source Lists": section((f"user/awesome-list{i}", 100 + i) for i in range(45)),
            "Backtesting": section((f"user/engine{i}", 100 + i) for i in range(35)),
        }
        final = ur.finalize_categories(grouped, {})
        sizes = {category: len(repos) for category, repos in final.items()}
        expected = {"Candidates to Review": 35, "Research Papers & Articles": 50, "Source Lists": 40,
                    "Backtesting": ur.CATEGORY_LIMIT}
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

    def test_curated_repos_are_never_cut(self):
        """With more curated repos than places, every curated repo stays and no other repo gets in (#30)."""
        lists = [f"seed/list{i}" for i in range(ur.LONGER_CATEGORIES["Source Lists"] + 2)]
        grouped = {"Source Lists": section([(name, 40) for name in lists] + [("big/awesome-quant", 9000)])}
        final = ur.finalize_categories(grouped, {name: "Source Lists" for name in lists})
        self.assertEqual(sorted(r["full_name"] for r in final["Source Lists"]), sorted(lists))

    def test_candidates_purged_from_public_readme(self):
        """Verify Candidates to Review is absent from public README and preserved internally."""
        readme_text = Path("README.md").read_text(encoding="utf-8")
        self.assertNotIn("- [Candidates to Review]", readme_text)
        self.assertNotIn("## Candidates to Review", readme_text)

        data_json = json.loads(Path("data/github_repos.json").read_text(encoding="utf-8"))
        self.assertNotIn("Candidates to Review", data_json)

        self.assertTrue(Path("data/candidates_to_review.json").exists())
        self.assertTrue(Path("data/candidates_to_review.md").exists())

    def test_empty_sections_are_left_out_of_the_readme(self):
        """A section with no entries gets no heading and no link in the contents (#34)."""
        def repo(name):
            return {"full_name": f"dev/{name}", "html_url": f"https://github.com/dev/{name}", "description": name}

        readme = ur.generate_readme({
            "Backtesting": [repo("backtester")],
            "Transaction Cost Analysis (TCA) & Market Impact": [],
            "Utilities": [repo("indicators")],
            "Candidates to Review": [repo("unsorted")],
        })
        self.assertIn("- [Backtesting](#backtesting)", readme)
        self.assertIn("- [Utilities](#utilities)", readme)
        self.assertLess(readme.index("## Backtesting"), readme.index("## Utilities"))
        self.assertNotIn("Transaction Cost Analysis", readme)
        self.assertNotIn("No repositories found", readme)
        self.assertNotIn("Candidates to Review", readme)

    def test_saved_data_files_load(self):
        """The saved data files have the shape the next run needs, so a broken hand edit fails here first (#47)."""
        for path in (ur.DATA_PATH, ur.CANDIDATES_JSON_PATH):
            ur.load_saved_records(path)

    def test_cornerstone_presence_in_readme(self):
        """Verify cornerstone repos are present in public README."""
        # The daily job runs this before committing. GitHub names ignore case, so a rename upstream that only
        # changes case mustn't stop the update.
        readme_text = Path("README.md").read_text(encoding="utf-8").lower()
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
        missing = [name for name in cornerstones if f"[{name.lower()}]" not in readme_text]
        self.assertEqual(missing, [], "cornerstone repos missing from README.md")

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


class TestKeywordRules(unittest.TestCase):
    """Keyword rules read whole words in the repo name and description, not the owner (#26)."""

    # Repos from #26 that the substring rules misfiled, with their real descriptions.
    ISSUE_EXAMPLES = [
        # DeFi & MEV, through "amm" inside OpenGamma, programming, Gamma and the owners' names
        ("tradingtechnologies/Strata", "Open source analytics and market risk library from OpenGamma", "Utilities"),
        ("NVIDIA/accelerated-quant-finance",
         "Quantitative finance example applications on GPUs using portable programming models.",
         "Hardware Acceleration (FPGA & GPU)"),
        ("livetennisapi/polymarket-tennis",
         "Polymarket tennis trading toolkit (Python, MIT, observe-only). Discover tennis markets on the Gamma API "
         "and match them to live tennis matches. Watch market price against live score, server and break point. "
         "The data layer for a Polymarket or Kalshi tennis trading bot.",
         "Data and Feeds"),
        ("grahammccain/chart-library-mcp",
         "MCP server for Chart Library — visual chart pattern search engine. Find similar historical stock charts "
         "and see what happened next.",
         "Utilities"),
        ("0xramm/Indian-Stock-Market-API",
         "Free REST API for NSE and BSE Indian stock market data. Real-time stock prices, company info, and market "
         "data via Yahoo Finance. Perfect for n8n, Zapier, trading bots, and automation. No API key required. "
         "Python Flask. MIT License.",
         "Data and Feeds"),
        # Alpha Research, through "alpha" in owners' and repos' names
        ("alphanome-ai/sec-parser",
         "Parse SEC EDGAR HTML documents into a tree of elements that correspond to the visual (semantic) structure "
         "of the document.",
         "Candidates to Review"),
        ("alpha-miner/Finance-Python",
         "python tools for Finance with the functionality of indicator calculation, business day calculation and so on.",
         "Utilities"),
        ("AlphaSmartDog/DeepLearningNotes", "机器学习和量化分析学习进行中", "Candidates to Review"),
        ("makeev/alphai-tui",
         "Open-source, Bloomberg-style stock dashboard for the terminal: live quotes and candlestick charts next to "
         "AI-scored news, SEC Form 4 insider filings and earnings reads from AlphAI. One Rust binary on ratatui.",
         "Financial Visualization & Dashboards"),
        # Interview / Learning, through "learn" inside Q-Learning and reinforcement_learning
        ("pskrunner14/trading-bot", "Stock Trading Bot using Deep Q-Learning", "Reinforcement Learning for Trading"),
        ("kh-kim/stock_market_reinforcement_learning",
         "This project provides a stock market environment using OpenGym with Deep Q-learning and Policy Gradient.",
         "Reinforcement Learning for Trading"),
        ("hackthemarket/gym-trading", "Environment for reinforcement-learning algorithmic trading models",
         "Reinforcement Learning for Trading"),
        # Academic Resources, through "book" inside orderbook and sportsbook
        ("0b01/tectonicdb", "Database for L2 orderbook", "Time-Series Databases & Data Infrastructure"),
        ("kachence/polymm",
         "A Polymarket sports market-making / arbitrage bot in Python - de-vig sportsbook odds, quote, hedge. "
         "The retired code behind a public $5k wallet.",
         "Market Making & Liquidity Provision"),
        # Rule order: time-series databases came after time series analysis
        ("OpenTSDB/opentsdb", "A scalable, distributed Time Series Database.",
         "Time-Series Databases & Data Infrastructure"),
        ("kairosdb/kairosdb", "Fast scalable time series database", "Time-Series Databases & Data Infrastructure"),
        ("man-group/arctic", "High performance datastore for time series and tick data",
         "Time-Series Databases & Data Infrastructure"),
        ("timescale/timescaledb",
         "A time-series database for high-performance real-time analytics packaged as a Postgres extension",
         "Time-Series Databases & Data Infrastructure"),
        # FPGA came after risk
        ("muditbhargava66/High-Frequency-Trading-FPGA-System",
         "The High-Frequency Trading FPGA System is an ultra-low latency platform for electronic trading on FPGAs. "
         "It features a TCP/IP stack, order matching engine, custom IP core, and risk management module for "
         "accelerated and reliable trade execution.",
         "Hardware Acceleration (FPGA & GPU)"),
        # Market data sources that list commodities among several asset classes went to FX & Commodities
        ("TickDB/tickdb-unified-realtime-marketdata-api",
         "TickDB: AI-native real time stock API and market data API for US/HK/CN stocks, forex, futures, crypto, "
         "indices and commodities. Skill, CLI, MCP, REST API and WebSocket. AI 原生实时股票 API 与金融行情数据 API，"
         "覆盖美股、港股、A股、外汇、期货、指数、大宗商品、加密货币。",
         "Data and Feeds"),
        ("londonstrategicedge/lse-data",
         "Live and historical market data for: Stocks, FX, crypto, commodities, indices and ETFs over WebSocket "
         "and REST.",
         "Data and Feeds"),
        # Candlestick patterns went to visualization before indicators could reach Utilities
        ("TA-Lib/ta-lib",
         "Technical analysis library: indicators and candlestick patterns, batch and streaming, native in C, Rust, "
         "Java, C#... and more",
         "Utilities"),
    ]

    # Repos the whole-word rules must still file where the substring rules did.
    UNCHANGED = [
        ("fasiondog/hikyuu",
         "An open-source, high-performance quantitative trading framework in C++/Python focused on strategy analysis "
         "and backtesting Trading model R&D · Ultra-fast engine · Efficient backtesting",
         "Research Frameworks"),
        ("bbcho/risktools-dev", "Risk tools for commodities trading and finance", "Foreign Exchange (FX) & Commodities"),
        ("Elenchev/order-book-heatmap",
         "OrderBook Heatmap visualizes the limit order book, compares resting limit orders and shows a time & sales "
         "log with live market data streamed directly from the Binance WS API. This was a short exploratory "
         "project. Keep in mind that a lot of work is needed for this to work in all market conditions.",
         "Market Microstructure"),
        ("andredumas/techan.js",
         "A visual, technical analysis and charting (Candlestick, OHLC, indicators) library built on D3.",
         "Financial Visualization & Dashboards"),
        ("cvxgrp/cvxportfolio", "Portfolio optimization and back-testing.", "Portfolio Optimization"),
        ("yhilpisch/py4fi2nd",
         "Jupyter Notebooks and code for Python for Finance (2nd ed., O'Reilly) by Yves Hilpisch.",
         "Academic Resources"),
        ("PacktPublishing/Python-for-Finance-Cookbook", "Python for Finance Cookbook, published by Packt",
         "Academic Resources"),
        ("financial-datasets/mcp-server",
         "An MCP server for interacting with the Financial Datasets stock market API.", "Data and Feeds"),
    ]

    # A repo for each rule that the cases above don't reach, so that switching off any rule fails a test.
    # Real repos with their real descriptions, which the substring rules filed the same way. Made-up dev/
    # repos stand in where no saved repo was filed correctly when these were written: TCA was empty (#34), and
    # the one repo in Interview / Learning, a stock predictor, was there only because "scikit-learn" contains "learn".
    RULE_EXAMPLES = [
        ("mhallsmoore/qstrader", "QuantStart.com - QSTrader backtesting simulation engine.", "Backtesting"),
        ("microsoft/MarS", "MarS: a Financial Market Simulation Engine Powered by Generative Foundation Model",
         "Simulation & Synthetic Data"),
        ("Jebel-Quant/jquantstats", "Time series and portfolio analytics for quantitative finance.",
         "Performance Analytics & Attribution"),
        ("dppalomar/covFactorModel", "Covariance Matrix Estimation via Factor Models", "Factor Investing & Smart Beta"),
        ("ICT-FinD-Lab/alphagen",
         "Generating sets of formulaic alpha (predictive) stock factors via reinforcement learning.",
         "Alpha Research"),
        ("Zhihan1996/TradeTheEvent",
         '[ACL 2021-Findings] Implementation of "Trade the Event: Corporate Events Detection for News-Based '
         'Event-Driven Trading."',
         "Event-Driven Trading"),
        ("statsmodels/statsmodels", "Statsmodels: statistical modeling and econometrics in Python",
         "Time Series Analysis & Econometrics"),
        ("wilsonfreitas/R-fixedincome", "Fixed income tools for R", "Fixed Income & Credit Models"),
        ("The-Swarm-Corporation/Volara",
         "An open source risk-management tool built for stock and security risk analysis",
         "Risk Modeling"),
        ("dbrojas/optlib", "A library for financial options pricing written in Python.",
         "Derivatives & Options Pricing"),
        ("dev/tca-toolkit", "Transaction cost analysis and market impact models for equity orders",
         "Transaction Cost Analysis (TCA) & Market Impact"),
        ("pmxt-dev/pmxt",
         "CCXT for prediction markets. PMXT is a unified API for trading on Polymarket, Kalshi, and more.",
         "Brokerage & Exchange APIs (Execution Frameworks)"),
        ("fremantle-industries/tai",
         "A composable, real time, market data and trade execution toolkit. Built with Elixir, runs on the Erlang "
         "virtual machine",
         "Execution and HFT"),
        ("ValueCell-ai/valuecell", "ValueCell is a community-driven, multi-agent platform for financial applications.",
         "LLM / AI Agents for Finance"),
        ("dwallach1/Stocker", "Financial Web Scraper & Sentiment Classifier", "Financial NLP (Traditional)"),
        ("edtechre/pybroker", "Algorithmic Trading in Python with Machine Learning", "Machine Learning for Trading"),
        ("flashbots/mev-boost",
         "MEV-Boost allows Ethereum validators to source high-MEV blocks from a competitive builder marketplace",
         "DeFi & MEV"),
        ("mvkro1/Web-Scraper", "A Python-based web scraper for extracting financial data from multiple sources.",
         "Alternative Data & Web Scraping"),
        ("JackJacquier/QuantumComputing", "Quantum Computing for Finance", "Quantum Finance"),
        ("dev/quant-interview-prep", "Practice questions for quant trading interviews", "Interview / Learning"),
    ]

    def assert_classified(self, cases):
        for full_name, description, category in cases:
            with self.subTest(repo=full_name):
                repo = {"full_name": full_name, "description": description}
                self.assertEqual(ur.classify_repo(repo, {}), category)

    def test_examples_from_the_issue(self):
        self.assert_classified(self.ISSUE_EXAMPLES)

    def test_repos_filed_correctly_before_stay_put(self):
        self.assert_classified(self.UNCHANGED)

    def test_each_remaining_rule_files_a_repo(self):
        self.assert_classified(self.RULE_EXAMPLES)

    def test_other_repos_the_rules_now_file_correctly(self):
        self.assert_classified([
            # Hyphens in the name: pairs-trading
            ("marketneutral/pairs-trading-with-ML", "", "Statistical Arbitrage"),
            # A model trained on a GPU isn't hardware acceleration. Its deep neural network ties with crypto, and
            # machine learning comes first (#51).
            ("stefanoviana/deepalpha",
             "AI crypto trading bot with deep neural network (84.9% accuracy, 25 coins). BiLSTM + Attention trained on "
             "GPU. Bybit, Binance, OKX, Gate.io. Free cloud or self-hosted.",
             "Machine Learning for Trading"),
            # Not "alpha" in AIAlpha, and supervised learning isn't a lesson
            ("VivekPa/AIAlpha", "Use unsupervised and supervised learning to predict stocks", "Candidates to Review"),
            # Not "alpha" in AlphaQuanter: "Agentic Reinforcement Learning" decides
            ("horizon-llm/AlphaQuanter",
             "[ACL2026] AlphaQuanter: An End-to-End Tool-Orchestrated Agentic Reinforcement Learning Framework for "
             "Stock Trading.",
             "Reinforcement Learning for Trading"),
        ])

    def test_market_data_for_three_asset_classes_is_a_data_feed(self):
        self.assert_classified([
            ("dev/multi-asset-feed", "Real-time market data for stocks, futures and commodities", "Data and Feeds"),
            # Two asset classes still count, and FX & Commodities comes first in a tie with market data (#51)
            ("dev/commodity-feed", "Market data for commodities and futures", "Foreign Exchange (FX) & Commodities"),
            # An asset class outside the list still counts, and so do the brokers: both come first in a tie
            ("dev/feed-bot", "Crypto trading bot using market data for bitcoin, stocks and futures", "Crypto Quant"),
            ("dev/broker-sdk", "Broker API for stocks, futures, forex and real-time market data",
             "Brokerage & Exchange APIs (Execution Frameworks)"),
        ])

    def test_lists_are_found_by_the_repo_name(self):
        self.assert_classified([
            ("someone/awesome-quant-tools", "Tools for quants", "Source Lists"),
            ("awesome-dev/trade-notes", "Notes on trading", "Candidates to Review"),  # not by the owner's name
            ("dev/trade-bot", "An awesome trading bot", "Candidates to Review"),  # nor by the description
        ])

    def test_keywords_match_whole_words(self):
        cases = [
            # (text, keyword, whether it matches)
            ("analytics library from OpenGamma", "amm", False),
            ("portable programming models", "amm", False),
            ("an AMM simulator", "amm", True),
            ("routing across AMMs", "amm", True),  # plural
            ("Stock Trading Bot using Deep Q-Learning", "learn", False),
            ("learn quantitative finance", "learn", True),
            ("Database for L2 orderbook", "book", False),
            ("code for the book", "book", True),
            ("portfolio optimisation", "optimi*", True),  # * matches the rest of a word
            ("a suboptimal portfolio", "optimi*", False),
            ("A time-series database", "time series database", True),  # hyphens read as spaces
            ("stock_market_reinforcement_learning", "reinforcement learning", True),  # and underscores
            ("parses 10-K filings", "10-k", True),
            ("基于强化学习的股票交易", "强化学习", True),  # Chinese matches inside a run of characters
            ("基于LLM的量化交易", "llm", True),  # English matches next to Chinese characters
        ]
        for text, keyword, matches in cases:
            with self.subTest(text=text, keyword=keyword):
                self.assertEqual(ur.mentions(ur.keyword_text(text), keyword), matches)

    def test_the_owner_is_not_read(self):
        repo = {"full_name": "grahammccain/chart-library-mcp", "description": "MCP server for Chart Library"}
        self.assertEqual(ur.repo_keyword_text(repo), "chart library mcp mcp server for chart library")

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


class TestSectionScores(unittest.TestCase):
    """A repo is filed under the section its name, description and topics score highest for (#51)."""

    # The repos from #51, with their real descriptions and topics. The first three name markets and no section,
    # so no score files them: they're curated (see test_repos_no_section_scores_for_are_curated).
    ISSUE_EXAMPLES = [
        # Markets in a list, and topics that name them
        ("NoFxAiOS/nofx", "Your AI trading terminal assistant for US stocks, commodities, forex, and crypto.",
         ["ai-trading", "agentictrading", "ai", "trading", "arbitrage", "binance", "bitcoin", "exchange",
          "hyperliquid", "perp-dex", "forex", "metals", "stocks", "x402", "x402-agent", "commodities", "us-stocks"],
         "Candidates to Review"),
        # Markets in a list, and one topic each for backtesting, brokers and HFT
        ("StockSharp/StockSharp",
         "Algorithmic trading and quantitative trading open source platform to develop trading robots (stock "
         "markets, forex, crypto, bitcoins, and options).",
         ["trading-strategies", "trading-robots", "trading-platform", "algorithmic-trading-engine", "forex",
          "bitcoins", "broker", "quantitative-finance", "trading", "fixprotocol", "finance", "hft-trading",
          "interactive-brokers", "crypto", "cryptocurrency", "stocks", "backtesting", "c-sharp", "brokers",
          "algorithmic-trading"],
         "Candidates to Review"),
        # Asset types in a list
        ("JerBouma/FinanceDatabase",
         "This is a database of 300.000+ symbols containing Equities, ETFs, Funds, Indices, Currencies, "
         "Cryptocurrencies and Money Markets.",
         ["finance", "database", "financials", "analysis", "equities", "etfs", "funds", "indices", "futures",
          "currencies", "cryptocurrencies", "fundamental-analysis", "sector-analysis", "fundamentals", "stock-data",
          "stock-market", "moneymarkets", "openbb", "python"],
         "Candidates to Review"),
        # A curated list, whatever it lists
        ("firmai/financial-machine-learning",
         "A curated list of practical financial machine learning tools and applications.",
         ["quant", "quantitative-finance", "stock-market", "finance", "cryptocurrency", "trading-strategies",
          "algorithmic-trading", "investment"],
         "Source Lists"),
        # AI agents, outside the list of tasks they do
        ("The-Swarm-Corporation/AutoHedge",
         "Build your autonomous hedge fund in minutes. AutoHedge harnesses the power of swarm intelligence and AI "
         "agents to automate market analysis, risk management, and trade execution.",
         ["ai", "blackrock", "finance", "goldmansachs", "hedgefund", "jpmorgan", "ml", "quant",
          "quantitative-finance", "quantitative-trading", "trading"],
         "LLM / AI Agents for Finance"),
        # Alpha Vantage sells market data: it isn't alpha
        ("RomelTorres/alpha_vantage", "A python wrapper for Alpha Vantage API for financial data.",
         ["alpha-vantage", "pandas", "financial-data", "python", "stock", "alphavantage", "json", "finance",
          "api-wrapper", "cryptocurrency", "bitcoin"],
         "Data and Feeds"),
        # Market data for AI agents, who aren't what it is
        ("Hithink-Tech-Org/Financial-API",
         "同花顺官方 A股金融数据服务，提供股票实时行情、历史行情、财务报表、指数、板块、涨停等数据，"
         "适用于 AI Agent、量化研究和应用开发，支持 API、MCP、CLI 和 Python。Official "
         "Tonghuashun (HiThink) A-share financial data service providing real-time and historical stock market "
         "data, financial statements, indices, sectors and limit-up data for AI agents, quantitative research and "
         "application development.",
         ["a-share", "ai-agent", "china-stock-market", "cli", "duckdb", "financial-data", "mcp", "npm-package",
          "quantitative-finance", "rest-api"],
         "Data and Feeds"),
        # An AI trading agent that manages risk
        ("alsk1992/CloddsBot",
         "Open Source AI trading agent that operates autonomously across 1000+ markets - Polymarket, Kalshi, "
         "Binance, Hyperliquid, Solana DEXs, 5 EVM chains. Scans for edge, executes instantly, manages risk while "
         "you sleep. Agent commerce protocol for machine-to-machine payments. Self-hosted. Built on Claude.",
         ["ai", "arbitrage", "claude", "crypto", "defi", "ethereum", "futures", "kalshi", "polymarket",
          "prediction-markets", "solana", "telegram-bot", "trading", "trading-bot", "typescript", "agi", "hft",
          "hyperliquid", "pumpswap", "x402"],
         "LLM / AI Agents for Finance"),
        # scikit-learn is machine learning, not a lesson
        ("robertmartin8/MachineLearningStocks", "Using python and scikit-learn to make stock predictions",
         ["stock-prediction", "machine-learning", "scikit-learn", "python", "yahoo-finance", "stock",
          "historical-stock-fundamentals", "quantitative-finance", "algorithmic-trading", "trading", "sklearn",
          "tutorial", "guide", "data-science", "stock-prices"],
         "Machine Learning for Trading"),
        # Markets in a list, and indicator topics that break a tie with market data
        ("facioquo/stock-indicators-dotnet",
         "Stock Indicators for .NET is a C# NuGet package that transforms raw equity, commodity, forex, or "
         "cryptocurrency financial market price quotes into technical indicators and trading insights. You'll need "
         "this essential data in the investment tools that you're building for algorithmic trading, technical "
         "analysis, machine learning, or visual charting.",
         ["stock-trading", "stock-market", "indicators", "quantitative-finance", "algorithmic-trading",
          "historical-quotes", "stock-indicators", "technical-indicators", "nuget", "forex", "cryptocurrency",
          "stock-analysis", "package", "technical-analysis", "backtesting", "stock", "indicator"],
         "Utilities"),
    ]

    # A repo for each keyword, pair of words and fallback word in SECTION_RULES that mentions no other of its
    # section's, so that dropping any one fails a test. Each is "dev/example" with one of these descriptions.
    KEYWORD_EXAMPLES = {
        "Research Frameworks": ("A research framework", "A quantitative framework"),
        "Backtesting": ("Backtesting engine",),
        "Simulation & Synthetic Data": ("Synthetic data generator", "Market simulation", "Trading simulation",
                                        "Exchange simulation", "Simulation of synthetic prices"),
        "Performance Analytics & Attribution": ("Performance attribution", "Portfolio analytics",
                                                "Portfolio performance reports", "Performance analytics",
                                                "Tearsheets", "QuantStats reports", "Pyfolio reports"),
        "Factor Investing & Smart Beta": ("Smart beta strategies", "Factor investing", "Factor models",
                                          "Factor portfolios"),
        "Alpha Research": ("Alpha signals", "Factor mining"),
        "Statistical Arbitrage": ("Statistical arbitrage", "Pairs trading", "Pair trading", "Stat arb",
                                  "Arbitrage trading", "Crypto arbitrage"),
        "Event-Driven Trading": ("Corporate actions", "Event-driven trading", "Earnings trading"),
        "Market Making & Liquidity Provision": ("Market making", "Market makers", "Liquidity provision",
                                                "Avellaneda-Stoikov quotes"),
        "Time-Series Databases & Data Infrastructure": ("Timeseries database", "Tick database", "kdb+ scripts",
                                                        "QuestDB client", "Database for tick data",
                                                        "Datastore for time series", "Orderbook database",
                                                        "Order book database"),
        "Time Series Analysis & Econometrics": ("Econometrics", "Time series analysis", "Cointegration tests",
                                                "Causal inference", "计量经济学", "Statistical forecasting",
                                                "Probabilistic forecasting", "Hierarchical forecasting"),
        "Fixed Income & Credit Models": ("Fixed income analytics", "Bond pricing", "Yield curves",
                                         "Interest rate models", "Credit risk scoring"),
        "Foreign Exchange (FX) & Commodities": ("Foreign exchange rates", "FX trading", "Commodity prices"),
        "Portfolio Optimization": ("Portfolio optimisation", "Portfolio allocation", "Risk parity portfolios"),
        "Financial Visualization & Dashboards": ("Trading dashboard", "mplfinance plots", "Candlestick charts",
                                                 "Candlestick plots", "Financial visualization", "Option plotter"),
        "Hardware Acceleration (FPGA & GPU)": ("FPGA designs", "GPU accelerated", "GPU kernels in CUDA"),
        "Derivatives & Options Pricing": ("Option pricing", "Option greeks", "Option volatility surfaces",
                                          "Black-Scholes for options", "Heston model for options",
                                          "Derivatives pricing"),
        "Risk Modeling": ("Risk models", "Risk management", "Value at risk"),
        "Market Microstructure": ("Market microstructure", "Order book replay", "Order flow imbalance"),
        "Transaction Cost Analysis (TCA) & Market Impact": ("Transaction cost analysis", "Market impact",
                                                            "Slippage models", "TCA reports"),
        "Brokerage & Exchange APIs (Execution Frameworks)": ("Interactive Brokers", "IBKR", "Alpaca", "CCXT",
                                                             "Brokerage API"),
        "Execution and HFT": ("HFT", "High frequency", "Execution algorithms"),
        "Reinforcement Learning for Trading": ("Reinforcement learning", "Q-learning", "强化学习", "FinRL",
                                               "DRL trading"),
        "LLM / AI Agents for Finance": ("LLM", "GPT", "Large language models", "AI agents", "Agentic",
                                        "Multi-agent", "Financial agents", "Trading agents"),
        "Financial NLP (Traditional)": ("Financial NLP", "Finance sentiment", "NLP for SEC filings",
                                        "EDGAR sentiment", "10-K NLP"),
        "Machine Learning for Trading": ("Deep learning", "Machine learning", "Neural networks"),
        "DeFi & MEV": ("MEV bots", "Maximal extractable value", "AMM", "Impermanent loss"),
        "Crypto Quant": ("Cryptocurrency", "Bitcoin", "DeFi", "Binance", "KuCoin", "Huobi"),
        "Alternative Data & Web Scraping": ("Alternative data", "Finance scraper", "Financial news scraper",
                                            "Scraper for trading"),
        "Data and Feeds": ("Financial data", "Stock data", "TradingView", "金融資料", "行情", "Data API", "Data feed",
                           "Market data", "Dataset API"),
        "Quantum Finance": ("Quantum finance", "Quantum computing for finance", "Quantum computing for trading"),
        "Academic Resources": ("Online course", "Code for the book", "Cookbook", "Handbook", "Notebooks",
                               "Academic", "Code for a paper"),
        "Interview / Learning": ("Interview questions", "Tutorials", "Learn to trade"),
        "Source Lists": ("A curated list", "An awesome list"),
        "Utilities": ("Indicators", "Technical analysis", "A library", "Utils", "Utility", "Utilities"),
    }

    def assert_classified(self, cases):
        for full_name, description, topics, section in cases:
            with self.subTest(repo=full_name, description=description, topics=topics):
                repo = {"full_name": full_name, "description": description, "topics": topics}
                self.assertEqual(ur.classify_repo(repo, {}), section)

    def test_repos_from_the_issue(self):
        self.assert_classified(self.ISSUE_EXAMPLES)

    def test_repos_no_section_scores_for_are_curated(self):
        curated, _, _ = ur.load_curated_mappings()
        self.assertEqual(curated.get("nofxaios/nofx"), "LLM / AI Agents for Finance")
        self.assertEqual(curated.get("stocksharp/stocksharp"), "Research Frameworks")  # a trading platform, like vnpy
        self.assertEqual(curated.get("jerbouma/financedatabase"), "Data and Feeds")

    def test_lists_that_move_to_source_lists_are_curated(self):
        """The six lists the scores move to Source Lists are curated, so its limit never cuts them (#51)."""
        curated, _, _ = ur.load_curated_mappings()
        for name in ("firmai/financial-machine-learning", "botcrypto-io/awesome-crypto-trading-bots",
                     "offciercia/ultimate-defi-research-base", "cbailes/awesome-deep-trading", "akfamily/akhub",
                     "labinatorsolutions/awesome-institutional-trading"):
            with self.subTest(name=name):
                self.assertEqual(curated.get(name), "Source Lists")

    def test_repos_whose_topics_tip_a_tie_to_the_wrong_section_are_curated(self):
        """Their text ties the right section with others, and their topics add a point to another of those (#51)."""
        curated, _, _ = ur.load_curated_mappings()
        for name, section in (("husainm97/quant-lab-alpha", "Factor Investing & Smart Beta"),
                              ("mirror29/inalpha", "Research Frameworks"),
                              ("je-suis-tm/web-scraping", "Alternative Data & Web Scraping")):
            with self.subTest(name=name):
                self.assertEqual(curated.get(name), section)

    def test_the_tca_library_and_arcticdb_are_curated(self):
        """tcapy is curated so TCA keeps it whatever its searches return. ArcticDB is curated because no section
        rule files it, so it would go to Candidates to Review. Before #70, the domain check dropped it too, since
        its description names no finance term (#67). With the description and topics of its saved record, the
        test checks that it now passes the domain check and that no rule files it. If either changes, its
        curated note needs a second look (#70)."""
        curated, _, _ = ur.load_curated_mappings()
        for name, section in (("cuemacro/tcapy", "Transaction Cost Analysis (TCA) & Market Impact"),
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

    def test_repos_the_tca_searches_find_are_filed_there(self):
        """The phrase searches for TCA find these repos. Their real names, descriptions and topics pass the domain
        check and file them under TCA, so the section fills once the run finds them (#67)."""
        found = [
            ("cuemacro/tcapy", "Open source TCA (transaction cost analysis) Python library for FX spot", []),
            ("viai957/Optimal-Portfolio-Transactions",
             "We consider the execution of portfolio transactions with the aim of minimizing a combination of "
             "risk and transaction costs arising from permanent and temporary market impact. As an example, "
             "assume that you have a certain number of stocks that you want to sell within a given time "
             "frame. If you place this sell order directly to the market as it is, transaction costs may rise "
             "due to temporary market impact. On the other hand, if you split up into pieces in time, cost "
             "may rise due to volatility in the stock price", []),
            ("shubhamcodez/Market-Impact-Model",
             "The model focuses on predicting the impact of trading activities on stock prices using order "
             "flow imbalance, trading volume and price change", ["algorithmic-trading", "quantitative-trading"]),
        ]
        for full_name, description, topics in found:
            repo = {"full_name": full_name, "description": description, "topics": topics}
            with self.subTest(repo=full_name):
                self.assertTrue(ur.is_domain_relevant(repo))
                self.assertEqual(ur.classify_repo(repo, {}), "Transaction Cost Analysis (TCA) & Market Impact")

    def test_sections_with_searches_have_rules(self):
        """The rules file what the searches find, so a section with searches but no rule gets none of it. A rule
        for a section missing from CATEGORIES would add a section of its own (#67)."""
        ruled = {rule.section for rule in ur.SECTION_RULES}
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

    def test_each_keyword_files_a_repo_by_itself(self):
        self.assert_classified([("dev/example", description, [], section)
                                for section, descriptions in self.KEYWORD_EXAMPLES.items()
                                for description in descriptions])

    def test_every_keyword_has_an_example(self):
        for rule in ur.SECTION_RULES:
            texts = [ur.keyword_text(description) for description in self.KEYWORD_EXAMPLES.get(rule.section, ())]
            for keyword in rule.keywords + rule.fallback_keywords:
                with self.subTest(section=rule.section, keyword=keyword):
                    self.assertTrue(any(ur.mentions(text, keyword) for text in texts))
            for first, second in rule.pairs:
                for words, partners in ((first, second), (second, first)):
                    for word in words:
                        with self.subTest(section=rule.section, keyword=word):
                            self.assertTrue(any(ur.mentions(text, word) and ur.mentions(text, *partners)
                                                for text in texts))

    def test_names_and_phrases_are_read_as_what_they_mean(self):
        cases = [
            ("dev/example", "Stock predictions with scikit-learn", [], "Machine Learning for Trading"),  # not a lesson
            ("dev/example", "Alpha Vantage client", [], "Data and Feeds"),  # not alpha research
            ("dev/example", "Paper trading bot", [], "Candidates to Review"),  # not a paper
            ("dev/example", "Automated market maker", [], "DeFi & MEV"),  # not market making
            ("dev/example", "Non-options volatility strategies", [], "Candidates to Review"),  # not options pricing
            ("dev/example", "Non-option volatility strategy", [], "Candidates to Review"),  # singular too
            ("dev/example", "HFT on NetFPGA", [], "Hardware Acceleration (FPGA & GPU)"),  # an FPGA platform
            ("dev/example", "Python client", ["alpha-vantage", "stock-data"], "Data and Feeds"),  # in topics too
        ]
        self.assert_classified(cases)
        texts = [ur.keyword_text(description) for _, description, _, _ in cases]
        for phrase in ur.READ_AS:
            with self.subTest(phrase=phrase):
                self.assertTrue(any(ur.mentions(text, phrase) for text in texts))

    def test_a_keyword_in_a_list_counts_less_than_one_outside(self):
        toolkit = {"full_name": "dev/example",
                   "description": "Alpha research toolkit: backtesting, risk models and portfolio optimization"}
        self.assertEqual(ur.section_scores(toolkit), {"Backtesting": 1, "Alpha Research": 2,
                                                      "Portfolio Optimization": 1, "Risk Modeling": 1})
        self.assert_classified([
            # Backtesting comes first in a tie, but here it's one of the things the toolkit does
            (toolkit["full_name"], toolkit["description"], [], "Alpha Research"),
            # In "X, including A, B and C", X isn't one of the items
            ("dev/example", "Risk management toolkit, including backtests, factor models and alpha signals", [],
             "Risk Modeling"),
            # Alternative data is the last item of a list, which runs two words past its "and"
            ("Finnhub-Stock-API/finnhub-python",
             "Finnhub Python API Client. Finnhub API provides institutional-grade financial data to investors, fintech "
             "startups and investment firms. We support real-time stock price, global fundamentals, global ETFs "
             "holdings and alternative data. https://finnhub.io/docs/api",
             ["finnhub", "stock", "api"],
             "Data and Feeds"),
            # "Agentic" is in the middle of a long part between commas, which isn't an item
            ("OpenByteInc/QuantDinger",
             "The most complete open-source, self-hosted Agentic Trading OS—AI research, Python strategies, factor "
             "discovery, backtesting, optimization, paper/live multi-asset execution, risk controls, monitoring, MCP, "
             "and multi-tenant SaaS in one auditable stack.",
             ["quantitative-finance", "quant", "python", "fintech", "backtesting", "finance", "crypto", "mcp-server",
              "agentic-ai", "ai-agents", "investment", "llm", "market-data", "mcp", "multi-agent",
              "portfolio-management", "risk-management", "self-hosted", "stock-market", "technical-analysis"],
             "LLM / AI Agents for Finance"),
        ])

    def test_list_items_are_the_words_around_commas(self):
        def kept(text):
            return re.findall(r"\w+", ur.outside_lists(ur.keyword_text(text)))

        # Two words before each comma and two after it, and in the last part, through two words past "and"
        self.assertEqual(kept("Alpha signals in a backtesting engine, risk models and alerts"),
                         ["alpha", "signals", "in", "a"])
        self.assertEqual(kept("We support real-time stock price, global fundamentals, global ETFs holdings and "
                              "alternative data"), ["we", "support", "real", "time"])
        # A long part between commas keeps its middle
        self.assertEqual(kept("Data tools, a fast pairs trading engine in Rust, and charts"),
                         ["pairs", "trading", "engine"])
        # A lead-in isn't an item
        self.assertEqual(kept("A toolkit, including backtests, risk models and alerts"), ["a", "toolkit"])
        self.assertEqual(kept("A toolkit, such as backtests, risk models and alerts"), ["a", "toolkit"])
        self.assertEqual(kept("A toolkit, like backtests, risk models and alerts"), ["a", "toolkit"])
        # "e.g." ends a clause, which keeps the words before it out of the list too
        self.assertEqual(kept("A toolkit, e.g. backtests, risk models and alerts"), ["a", "toolkit", "e", "g"])
        # A list ends with its clause
        self.assertEqual(kept("Backtesting engine. Charts, alerts and reports"), ["backtesting", "engine"])
        # Chinese commas separate items too
        self.assertEqual(kept("回测引擎、风控模型、行情数据"), [])
        # Not lists: no comma, or two parts without "and" or "or"
        self.assertEqual(kept("Backtests for stocks and futures"), ["backtests", "for", "stocks", "and", "futures"])
        self.assertEqual(kept("A framework for quants, with backtests"),
                         ["a", "framework", "for", "quants", "with", "backtests"])

    def test_the_name_isnt_read_into_a_list_that_opens_the_description(self):
        # "backtester" is a clause of its own, not an item of "Fast, simple and made for crypto traders", so it
        # scores as much as the crypto the repo is for, and comes first
        self.assert_classified([("dev/backtester", "Fast, simple and made for crypto traders", [], "Backtesting")])

    def test_an_asset_class_in_a_list_of_three_counts_nothing(self):
        self.assert_classified([
            # A terminal for many markets isn't about any one of them
            ("dev/example", "AI trading terminal for stocks, commodities, forex and crypto", [],
             "Candidates to Review"),
            # Outside the list, an asset class still counts
            ("dev/example", "Crypto trading terminal for stocks, commodities and forex", [], "Crypto Quant"),
            # Two asset classes still count, and FX & Commodities comes first in a tie
            ("dev/example", "Trading terminal for commodities and crypto", [], "Foreign Exchange (FX) & Commodities"),
            # Topics that name three asset classes are read the same way
            ("dev/example", "Trading terminal", ["crypto", "bitcoin", "forex", "stocks"], "Candidates to Review"),
            ("dev/example", "Trading terminal", ["crypto", "bitcoin"], "Crypto Quant"),
        ])

    def test_topics_file_a_repo_by_themselves_only_when_two_name_the_same_section(self):
        self.assert_classified([
            # market-data and stock-data
            ("dpguthrie/yahooquery", "Python wrapper for an unofficial Yahoo Finance API",
             ["yahoo-finance-api", "yahoo-finance", "stock-data", "pandas", "market-data", "python", "finance",
              "stock-market", "api", "api-wrapper"],
             "Data and Feeds"),
            # machine-learning, scikit-learn and deep-learning
            ("ScottfreeLLC/AlphaPy", "Python AutoML for Trading Systems and Sports Betting",
             ["machine-learning", "predictive-analytics", "classification", "regression", "scikit-learn", "pandas",
              "trading", "stocks", "sports", "portfolio", "cryptocurrency", "trading-strategies", "keras",
              "data-science", "python", "iex", "deep-learning", "trading-platform", "time-series-analysis",
              "backtesting"],
             "Machine Learning for Trading"),
            # llm alone: a broker's API samples
            ("koreainvestment/open-trading-api", "Korea Investment & Securities Open API Github",
             ["ai-trading", "api-samples", "autotrade", "chatgpt", "claude", "finance", "investment", "koreainvestment",
              "llm", "openapi", "python", "realtime", "rest-api", "stock-trading", "stocks", "trading", "trading-api",
              "websocket", "open-trading-api", "mcp"],
             "Candidates to Review"),
            # backtester and interactive-brokers name a section each
            ("ranaroussi/qtpylib", "QTPyLib, Pythonic Algorithmic Trading",
             ["algotrading", "quantitative-finance", "interactivebrokers", "backtester", "algo-trading",
              "interactive-brokers", "algorithmic-trading"],
             "Candidates to Review"),
            # portfolio is half of a pair of words, and names nothing alone
            ("ghostfolio/ghostfolio",
             "Open Source Wealth Management Software. Angular + NestJS + Prisma + Nx + TypeScript 🤍",
             ["wealth-management", "web", "software", "angular", "typescript", "prisma", "portfolio", "etf", "stock",
              "nestjs", "tracker", "oss", "finance", "fintech", "investing", "trading", "personal-finance",
              "ghostfolio"],
             "Candidates to Review"),
            # awesome and awesome-list: topics read the name keyword too
            ("akfamily/akhub",
             "AKHub：金融与经济数据工具、数据源、量化投研框架和学习资源合集 | "
             "A curated hub of financial data tools, data sources, quant research frameworks and learning resources",
             ["data-science", "data", "akshare", "awesome", "awesome-list", "finance", "financial-data", "quant",
              "stock-data", "backtesting", "quantitative-finance"],
             "Source Lists"),
        ])

    def test_a_tie_goes_to_the_section_listed_first(self):
        self.assert_classified([
            # Pricing derivatives ties with managing their risk, and Derivatives & Options Pricing comes first
            ("FinancePy-Org/FinancePy",
             "A Python Finance Library that focuses on the pricing and risk-management of Financial Derivatives, "
             "including fixed-income, equity, FX and credit derivatives.",
             ["risk", "pricing", "risk-management", "asset-allocation", "finance", "valuation", "python",
              "derivatives-pricing", "numba", "bonds", "students", "fixed-income", "derivatives", "investment",
              "currency", "credit"],
             "Derivatives & Options Pricing"),
        ])

    def test_a_topic_adds_to_a_section_the_text_names(self):
        self.assert_classified([
            ("dev/example", "Backtesting and execution engine", [], "Backtesting"),  # first in a tie
            ("dev/example", "Backtesting and execution engine", ["hft"], "Execution and HFT"),
        ])

    def test_generic_words_decide_only_when_nothing_else_does(self):
        self.assert_classified([
            ("dev/example", "A library for quants", [], "Utilities"),
            # Outside a list, a generic word doesn't beat the specific ones in it
            ("dev/example", "Python library: backtesting, alpha signals and risk models", [], "Backtesting"),
            ("dev/example", "Learn to trade: backtesting, alpha signals and risk models", [], "Backtesting"),
            ("dev/example", "Code for a paper: backtesting, alpha signals and risk models", [], "Backtesting"),
            # In a list, a generic word counts less too
            ("dev/example", "Utility scripts: papers, charts and tables", [], "Utilities"),
            # and topics aren't read for them
            ("dev/example", "Tools for quants", ["library", "utilities"], "Candidates to Review"),
        ])

    def test_a_list_goes_to_source_lists_whatever_it_lists(self):
        # Backtesting scores as much, and would come first in a tie
        self.assert_classified([("dev/awesome-backtesting", "Backtesting frameworks and engines", [], "Source Lists")])


# A push date that stays within MAX_DAYS_SINCE_PUSH whenever the tests run.
RECENT_PUSH = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=30)).strftime("%Y-%m-%dT%H:%M:%SZ")


def gql_node(db_id, name, stars=100, forks=10, archived=False,
             description="Event-driven backtesting engine for trading", topics=()):
    """A GraphQL Repository node as returned for the RepoFields fragment."""
    return {
        "databaseId": db_id,
        "nameWithOwner": name,
        "url": f"https://github.com/{name}",
        "description": description,
        "stargazerCount": stars,
        "forkCount": forks,
        "pushedAt": RECENT_PUSH,
        "isArchived": archived,
        "isFork": False,
        "primaryLanguage": {"name": "Python"},
        "licenseInfo": {"spdxId": "MIT"},
        "repositoryTopics": {"nodes": [{"topic": {"name": topic}} for topic in topics]},
    }


class FakeGraphQL:
    """Stands in for requests.post against the GitHub GraphQL API.

    `table` maps lower-case "owner/name" to a node (found), None (NOT_FOUND) or "ERROR"
    (another error type). Names not in the table are reported as NOT_FOUND. `status` is the
    HTTP status of every call, or a list with one status per call (the last one repeats).
    `queries` lists the names each call looked up, lower-case and sorted.
    """

    QUERY_FIELD_RE = re.compile(r'(r\d+): repository\(owner: "([^"]+)", name: "([^"]+)"\)')

    def __init__(self, table, status=200):
        self.table = table
        self.statuses = status if isinstance(status, list) else [status]
        self.calls = 0
        self.queries = []

    def __call__(self, url, json=None, headers=None, timeout=None):
        response = mock.Mock()
        response.status_code = self.statuses[min(self.calls, len(self.statuses) - 1)]
        self.calls += 1
        response.headers = {}
        response.text = "upstream error"
        fields = self.QUERY_FIELD_RE.findall(json["query"])
        self.queries.append(sorted(f"{owner}/{name}".lower() for _, owner, name in fields))
        data, errors = {}, []
        for alias, owner, name in fields:
            node = self.table.get(f"{owner}/{name}".lower())
            data[alias] = node if isinstance(node, dict) else None
            if not isinstance(node, dict):
                error_type = "FORBIDDEN" if node == "ERROR" else "NOT_FOUND"
                errors.append({"type": error_type, "path": [alias], "message": f"{owner}/{name}"})
        response.json.return_value = {"data": data, "errors": errors}
        return response


def rest_repo(repo_id, name, stars=100, forks=10, description="Event-driven backtesting engine for trading", topics=()):
    """A repository as GitHub's REST API returns it, as from GET /repositories/{id}, with a few of its other fields."""
    return {
        "id": repo_id,
        "node_id": f"R_test{repo_id}",
        "full_name": name,
        "owner": {"login": name.split("/")[0]},
        "html_url": f"https://github.com/{name}",
        "description": description,
        "fork": False,
        "pushed_at": RECENT_PUSH,
        "stargazers_count": stars,
        "watchers_count": stars,
        "language": "Python",
        "forks_count": forks,
        "archived": False,
        "license": {"key": "mit", "name": "MIT License", "spdx_id": "MIT"},
        "topics": list(topics),
        "forks": forks,
    }


class FakeRestById:
    """Stands in for requests.get against GitHub's REST lookup by id, GET /repositories/{id} (#44).

    `answers` maps a repo id to a repository (see rest_repo), an HTTP status to answer with, or an
    exception to raise. `ids` lists the ids asked for, in order. A GET of any other URL fails the test.
    """

    PREFIX = "https://api.github.com/repositories/"

    def __init__(self, answers):
        self.answers, self.ids = answers, []

    def __call__(self, url, headers=None, timeout=None):
        if not url.startswith(self.PREFIX):
            raise AssertionError(f"unexpected HTTP GET: {url}")
        repo_id = int(url[len(self.PREFIX):])
        self.ids.append(repo_id)
        answer = self.answers[repo_id]
        if isinstance(answer, Exception):
            raise answer
        if isinstance(answer, int):
            return api_response(answer, {"message": "Not Found" if answer == 404 else "Server Error"})
        return api_response(200, answer)


def saved_record(name, **extra):
    """A GitHub record as stored in data/github_repos.json before ids were saved."""
    record = {
        "full_name": name,
        "type": "github",
        "html_url": f"https://github.com/{name}",
        "description": "Event-driven backtesting engine for trading",
        "stars": 50,
        "stargazers_count": 50,
        "forks": 0,
        "forks_count": 0,
        "pushed_at": RECENT_PUSH,
    }
    record.update(extra)
    return record


def section(names_and_stars):
    """A category as collect_repositories() groups it, {html_url: record}, from (name, stars) pairs."""
    records = (saved_record(name, stars=stars, stargazers_count=stars) for name, stars in names_and_stars)
    return {record["html_url"]: record for record in records}


def scholar_result(name):
    """A Google Scholar result as SerpApi returns it, with its link at https://scholar.example/<name>."""
    return {"title": f"Paper {name}", "link": f"https://scholar.example/{name}", "snippet": "An abstract.",
            "publication_info": {"summary": "A Author - Journal, 2024 - example.org"}}


def saved_scholar_result(name, days_ago):
    """A Google Scholar result as saved `days_ago` days after it was found, or before found_at was saved, if None."""
    record = {"type": "paper", "source": "scholar", "search_keyword": "saved keyword", "full_name": f"Paper {name}",
              "html_url": f"https://scholar.example/{name}", "description": "An abstract.", "pushed_at": None,
              "seed_discovered": True}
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
              "downloads": downloads, "pushed_at": RECENT_PUSH, "seed_discovered": True}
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

    def __call__(self, url, params=None, timeout=None):
        prefix = "https://huggingface.co/"
        if not url.startswith(prefix):
            raise AssertionError(f"unexpected HTTP GET: {url}")
        path = url[len(prefix):]
        if path.endswith(self.CARD_PATH):
            key = path[: -len(self.CARD_PATH)]
            answer = self.cards.get(key, 404)
        else:
            if not path.startswith("api/"):
                raise AssertionError(f"unexpected HTTP GET: {url}")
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
    """Offline tests for metadata refresh (#24) and cross-category dedupe (#25)."""

    TOKEN_HEADERS = {"Authorization": "Bearer test-token"}
    # Uncurated, this description is classified as Statistical Arbitrage, which comes before the
    # curated category (Risk Modeling) in category order, so a tie in dedupe would keep that copy.
    ARB_DESC = "Statistical arbitrage and pairs trading research toolkit"
    CURATED_UNDER_OLD_NAME = {"old-owner/arbkit": {"category": "Risk Modeling"}}

    def setUp(self):
        for patcher in (
            mock.patch.object(ur.time, "sleep", lambda *_: None),
            # Any real network call is a test failure.
            mock.patch.object(ur.requests, "get", side_effect=AssertionError("unexpected HTTP GET")),
            mock.patch.object(ur.requests, "post", side_effect=AssertionError("unexpected HTTP POST")),
        ):
            patcher.start()
            self.addCleanup(patcher.stop)

    def refresh(self, records, table, headers=None, status=200, extra_names=(), curated_ids=None):
        fake = FakeGraphQL(table, status=status)
        with mock.patch.object(ur.requests, "post", fake):
            kept, renamed = ur.refresh_github_records(records, self.TOKEN_HEADERS if headers is None else headers,
                                                      extra_names, curated_ids)
        return kept, renamed, fake

    def test_refresh_updates_stale_metadata_and_follows_renames(self):
        record = saved_record("old-owner/engine", _cached=True)
        kept, renamed, _ = self.refresh([record], {"old-owner/engine": gql_node(101, "new-owner/engine", 900, 120)})
        self.assertEqual(renamed, {"old-owner/engine": "new-owner/engine"})
        repo = kept[0]
        self.assertEqual(repo["full_name"], "new-owner/engine")
        self.assertEqual(repo["html_url"], "https://github.com/new-owner/engine")
        self.assertEqual(repo["id"], 101)
        self.assertEqual((repo["stars"], repo["stargazers_count"]), (900, 900))
        self.assertEqual((repo["forks"], repo["forks_count"]), (120, 120))
        self.assertEqual(repo["license"], "MIT")
        self.assertNotIn("_cached", repo)

    def test_refresh_reads_topics(self):
        """Topics are asked for with the rest of a repo's metadata, and replace the saved ones (#51)."""
        self.assertIn("repositoryTopics(first: 20) { nodes { topic { name } } }", ur.GRAPHQL_REPO_FRAGMENT)
        record = saved_record("owner/engine", topics=["old-topic"])
        node = gql_node(101, "owner/engine", topics=("backtesting", "python"))
        kept, _, _ = self.refresh([record], {"owner/engine": node})
        self.assertEqual(kept[0]["topics"], ["backtesting", "python"])

    def test_refresh_drops_missing_repos_and_keeps_failed_lookups(self):
        paper = {"type": "paper", "full_name": "A paper", "html_url": "https://arxiv.org/abs/2401.00001"}
        records = [saved_record("gone/repo"), saved_record("blocked/repo", _cached=True), paper]
        with contextlib.redirect_stderr(io.StringIO()) as log:
            kept, _, _ = self.refresh(records, {"gone/repo": None, "blocked/repo": "ERROR"})
        self.assertEqual([r["full_name"] for r in kept], ["blocked/repo", "A paper"])
        self.assertTrue(kept[0]["_cached"], "a failed lookup must keep the saved record unchanged")
        self.assertIn("::warning::Metadata refresh failed for 1 of 2 repos", log.getvalue())

    def test_refreshed_archived_repo_is_rejected(self):
        kept, _, _ = self.refresh([saved_record("some/archived")], {"some/archived": gql_node(7, "some/archived", archived=True)})
        self.assertTrue(ur.is_bad_repo(kept[0], {}))

    def test_refresh_fails_when_every_lookup_fails(self):
        # A token or API problem must fail the run, not quietly keep stale data (#24).
        records = [saved_record("a/b", _cached=True), saved_record("c/d", _cached=True)]
        fake = FakeGraphQL({}, status=502)
        # Capture stderr: on GitHub Actions, the ::error:: line would show as an error on a passing run.
        with (
            mock.patch.object(ur.requests, "post", fake),
            contextlib.redirect_stderr(io.StringIO()) as log,
            self.assertRaises(RuntimeError),
        ):
            ur.refresh_github_records(records, self.TOKEN_HEADERS)
        self.assertEqual(fake.calls, 3, "the batch should be retried before giving up")
        self.assertIn("::error::GitHub metadata refresh failed for all 2 repos", log.getvalue())

    def test_refresh_fails_when_too_many_repos_come_back_not_found(self):
        # GitHub also answers NOT_FOUND for repos the token can't see. A flood of them must fail the
        # run instead of deleting the list, while a normal day's deletions are still dropped.
        names = [f"owner/repo{i:03d}" for i in range(120)]
        table = {name: gql_node(i + 1, name) for i, name in enumerate(names)}
        with contextlib.redirect_stderr(io.StringIO()):
            # 11 of 120 is within the limit (a tenth of the answered lookups), so those are dropped.
            kept, _, _ = self.refresh([saved_record(name) for name in names], {**table, **dict.fromkeys(names[:11])})
        self.assertEqual([r["full_name"] for r in kept], names[11:])
        with contextlib.redirect_stderr(io.StringIO()) as log, self.assertRaises(RuntimeError):
            self.refresh([saved_record(name) for name in names], {})  # every name comes back NOT_FOUND
        self.assertIn("::error::GitHub reported 120 of 120 answered lookups as not found", log.getvalue())
        # The log names the first 20, so a token problem can be told apart from real deletions.
        self.assertEqual(log.getvalue().count("  not found: "), 20)
        self.assertIn("  not found: owner/repo000\n", log.getvalue())
        self.assertIn("  ... and 100 more\n", log.getvalue())

    def test_refresh_fails_when_the_only_answered_batch_is_all_not_found(self):
        # Every batch but the first fails, and the first answers NOT_FOUND for all 50 of its repos. The limit
        # counts answered lookups, so the run still fails; a tenth of all 550 names (55) would let it through.
        names = [f"owner/repo{i:03d}" for i in range(11 * ur.GRAPHQL_BATCH_SIZE)]
        with contextlib.redirect_stderr(io.StringIO()) as log, self.assertRaises(RuntimeError):
            self.refresh([saved_record(name) for name in names], {}, status=[200, 502])
        self.assertIn(f"::error::GitHub reported {ur.GRAPHQL_BATCH_SIZE} of {ur.GRAPHQL_BATCH_SIZE} answered lookups",
                      log.getvalue())

    def test_refresh_keeps_saved_data_for_a_failed_batch(self):
        # The first batch fails after its retries and the second succeeds: only the failed batch keeps
        # its saved data, the run goes on, and the warning counts the failed lookups.
        names = [f"owner/repo{i:02d}" for i in range(ur.GRAPHQL_BATCH_SIZE + 5)]
        table = {name: gql_node(i + 1, name) for i, name in enumerate(names)}
        records = [saved_record(name, _cached=True) for name in names]
        with contextlib.redirect_stderr(io.StringIO()) as log:
            kept, _, fake = self.refresh(records, table, status=[502, 502, 502, 200])
        self.assertEqual(fake.calls, 4)
        self.assertEqual([r["full_name"] for r in kept if r.get("_cached")], names[:ur.GRAPHQL_BATCH_SIZE])
        self.assertEqual([r["id"] for r in kept if not r.get("_cached")],
                         list(range(ur.GRAPHQL_BATCH_SIZE + 1, len(names) + 1)))
        self.assertIn(f"::warning::Metadata refresh failed for {ur.GRAPHQL_BATCH_SIZE} of {len(names)} repos",
                      log.getvalue())

    def refresh_with_ids(self, records, table, answers, extra_names=(), curated_ids=None):
        """Refresh `records` while GraphQL answers from `table`, and lookups by id from `answers` (see FakeRestById).
        `extra_names` and `curated_ids` are the curated names and ids passed to the refresh.

        Returns the records kept, the renames, the ids looked up, and the stderr log.
        """
        by_id = FakeRestById(answers)
        with mock.patch.object(ur.requests, "get", by_id), contextlib.redirect_stderr(io.StringIO()) as log:
            kept, renamed, _ = self.refresh(records, table, extra_names=extra_names, curated_ids=curated_ids)
        return kept, renamed, by_id.ids, log.getvalue()

    def test_refresh_follows_the_saved_id_when_another_repo_has_the_name(self):
        """A repo renamed after it was saved, whose old name another repo now has, is found by its id. No other
        repo is looked up by id: not one found under its saved id, saved without one, not found, or whose lookup
        failed (#44)."""
        records = [
            saved_record("Foo/Bar", id=1, description="Saved description"),  # GitHub's answers are keyed lower-case
            saved_record("owner/same", id=3),
            saved_record("owner/no-id"),  # saved before ids were: it can't be checked, and gets one
            saved_record("gone/repo", id=5),
            saved_record("blocked/repo", id=6),
        ]
        table = {
            "foo/bar": gql_node(2, "foo/bar", description="Another repo, created under the old name"),
            "owner/same": gql_node(3, "owner/same"),
            "owner/no-id": gql_node(4, "owner/no-id"),
            "gone/repo": None,
            "blocked/repo": "ERROR",
        }
        moved = rest_repo(1, "foo/bar-legacy", stars=900, description="The saved repo, renamed")
        kept, renamed, ids, log = self.refresh_with_ids(records, table, {1: moved})
        self.assertEqual(ids, [1])
        self.assertEqual(renamed, {"foo/bar": "foo/bar-legacy"})
        self.assertEqual([(r["full_name"], r["id"]) for r in kept],
                         [("foo/bar-legacy", 1), ("owner/same", 3), ("owner/no-id", 4), ("blocked/repo", 6)])
        self.assertEqual((kept[0]["html_url"], kept[0]["stars"], kept[0]["description"]),
                         ("https://github.com/foo/bar-legacy", 900, "The saved repo, renamed"))
        self.assertIn("reused name: foo/bar is now repo id 2, not the saved id 1", log)

    def test_a_repo_looked_up_by_id_gets_the_fields_of_one_looked_up_by_name(self):
        """GitHub's REST answer for a repo makes the same record as its GraphQL answer (#44)."""
        node = gql_node(1, "foo/bar", stars=900, forks=120, archived=True, topics=("backtesting", "python"))
        node["isFork"] = True
        rest = rest_repo(1, "foo/bar", stars=900, forks=120, topics=("backtesting", "python"))
        rest.update(archived=True, fork=True)
        self.assertEqual(ur.rest_repo_to_record(rest), ur.graphql_repo_to_record(node))

    def test_refresh_drops_a_saved_repo_that_is_gone_when_another_has_its_name(self):
        """No repo has the saved id any more (deleted, maybe then created again): the record is dropped (#44)."""
        records = [saved_record("foo/bar", id=1), saved_record("owner/same", id=3)]
        table = {"foo/bar": gql_node(2, "foo/bar"), "owner/same": gql_node(3, "owner/same")}
        kept, renamed, ids, log = self.refresh_with_ids(records, table, {1: 404})
        self.assertEqual(([r["full_name"] for r in kept], renamed, ids), (["owner/same"], {}, [1]))
        self.assertIn("  not found: foo/bar\n", log)

    def test_refresh_keeps_saved_data_when_the_lookup_by_id_fails(self):
        """If the saved repo can't be looked up by id, the record is kept as saved, as for any failed lookup (#44)."""
        for failure in (500, ur.requests.ConnectionError("connection reset")):
            with self.subTest(failure=failure):
                records = [saved_record("foo/bar", id=1, _cached=True), saved_record("owner/same", id=3)]
                table = {
                    # The other repo under the name has moved since: that isn't a rename of the saved repo.
                    "foo/bar": gql_node(2, "new-owner/bar", description="Another repo"),
                    "owner/same": gql_node(3, "owner/same"),
                }
                kept, renamed, ids, log = self.refresh_with_ids(records, table, {1: failure})
                self.assertEqual((renamed, ids), ({}, [1]))
                self.assertEqual((kept[0]["full_name"], kept[0]["id"]), ("foo/bar", 1))
                self.assertTrue(kept[0]["_cached"], "a failed lookup must keep the saved record unchanged")
                self.assertIn("lookup by id failed for foo/bar (id 1)", log)
                self.assertIn("::warning::Metadata refresh failed for 1 of 2 repos", log)

    def test_refresh_follows_a_curated_id_when_another_repo_has_the_curated_name(self):
        """A curated name is checked against the id curated for it on every run, so its repo is found when no saved
        record has the name any more, as after the run that moved the record to the repo's new name. A curated name
        found under its curated id, or curated without one, isn't looked up by id (#44)."""
        records = [saved_record("foo/bar-legacy", id=1), saved_record("owner/same", id=3)]
        table = {
            "foo/bar": gql_node(2, "foo/bar", description="Another repo, created under the old name"),
            "foo/bar-legacy": gql_node(1, "foo/bar-legacy"),
            "owner/same": gql_node(3, "owner/same"),
            "owner/no-id": gql_node(4, "owner/no-id"),
        }
        kept, renamed, ids, log = self.refresh_with_ids(
            records, table, {1: rest_repo(1, "foo/bar-legacy")},
            extra_names=["Foo/Bar", "owner/same", "owner/no-id"], curated_ids={"foo/bar": 1, "owner/same": 3})
        self.assertEqual(ids, [1])
        self.assertEqual(renamed, {"foo/bar": "foo/bar-legacy"})
        self.assertEqual([(r["full_name"], r["id"]) for r in kept], [("foo/bar-legacy", 1), ("owner/same", 3)])
        self.assertIn("reused name: foo/bar is now repo id 2, not the curated id 1", log)
        self.assertIn("::warning::Curated name foo/bar now belongs to repo id 2, not its curated id 1, so the entry "
                      "follows repo 1, now named foo/bar-legacy.", log)

    def test_a_curated_id_wins_over_a_saved_one_for_the_same_name(self):
        """A record saved under a curated name with another repo's id, as one saved before the id was curated could
        be, gives way to the curated repo, found by its id: the curated id says which repo the name means (#44)."""
        other_desc = "Another repo, created under the old name"
        records = [saved_record("foo/bar", id=2, description=other_desc)]
        table = {"foo/bar": gql_node(2, "foo/bar", description=other_desc)}
        moved = rest_repo(1, "foo/bar-legacy", description="The curated repo, renamed")
        kept, renamed, ids, _ = self.refresh_with_ids(records, table, {1: moved}, extra_names=["foo/bar"],
                                                      curated_ids={"foo/bar": 1})
        self.assertEqual((ids, renamed), ([1], {"foo/bar": "foo/bar-legacy"}))
        self.assertEqual([(r["full_name"], r["id"], r["description"]) for r in kept],
                         [("foo/bar-legacy", 1, "The curated repo, renamed")])

    def test_the_run_warns_when_it_follows_a_curated_id(self):
        """The run can't tell a curated repo renamed after another repo took its name from a mistyped curated id that
        is another repo's id: it follows both, to the repo with that id. So it warns, on every run until the entry is
        updated: with nothing saved under the curated name, the data test can't catch the mistyped id. A followed
        saved id needs no warning, since its record moves to the new name, and a curated id that no repo has gets
        none here, since the curated pass warns about that name (#44)."""
        records = [saved_record("foo/bar", id=1)]
        table = {
            "owner/engine": gql_node(10, "owner/engine"),
            "owner/gone": gql_node(8, "owner/gone"),
            "foo/bar": gql_node(2, "foo/bar", description="Another repo, created under the old name"),
        }
        answers = {999: rest_repo(999, "someone/todo-app", stars=3, description="A to-do list app"), 7: 404,
                   1: rest_repo(1, "foo/bar-legacy")}
        _, renamed, ids, log = self.refresh_with_ids(
            records, table, answers, extra_names=["owner/engine", "owner/gone"],
            curated_ids={"owner/engine": 999, "owner/gone": 7})
        self.assertEqual(sorted(ids), [1, 7, 999])
        self.assertEqual(renamed, {"foo/bar": "foo/bar-legacy", "owner/engine": "someone/todo-app"})
        self.assertIn("reused name: owner/engine is now repo id 10, not the curated id 999", log)
        warnings = [line for line in log.splitlines() if line.startswith("::warning::")]
        self.assertEqual(warnings, [
            "::warning::Curated name owner/engine now belongs to repo id 10, not its curated id 999, so the entry "
            "follows repo 999, now named someone/todo-app. If that's the curated repo, update the entry's name in "
            "data/curated_mappings.json; if not, correct its id there."])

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

    def test_refresh_keeps_saved_description_when_github_has_none(self):
        records = [saved_record("a/blank", description="Hand-written summary"),
                   saved_record("a/changed", description="Old description")]
        kept, _, _ = self.refresh(records, {
            "a/blank": gql_node(1, "a/blank", description=None),
            "a/changed": gql_node(2, "a/changed", description="New description"),
        })
        self.assertEqual([r["description"] for r in kept], ["Hand-written summary", "New description"])

    def test_refresh_is_skipped_without_token(self):
        records = [saved_record("a/b")]
        kept, renamed, fake = self.refresh(records, {}, headers={})
        self.assertEqual(fake.calls, 0)
        self.assertEqual((kept, renamed), (records, {}))

    def test_refresh_batches_graphql_queries(self):
        names = [f"owner/repo{i}" for i in range(ur.GRAPHQL_BATCH_SIZE + 5)]
        table = {name: gql_node(i + 1, name) for i, name in enumerate(names)}
        kept, _, fake = self.refresh([saved_record(name) for name in names], table)
        self.assertEqual(fake.calls, 2)
        self.assertTrue(all(isinstance(r["id"], int) for r in kept))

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
        what fetch_repo_metadata returns; any other REST lookup fails the test. `candidates` is the
        saved candidates list (data/candidates_to_review.json), `pinned` the arXiv ids in
        data/pinned_papers.txt, and `keywords` the Scholar keywords in data/scholar_keywords.txt.
        """
        def fake_fetch_repo_metadata(owner, repo, _headers):
            name = f"{owner}/{repo}".lower()
            if name not in (rest or {}):
                raise AssertionError(f"unexpected REST lookup: {name}")
            return dict(rest[name])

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
        rest_meta = ur.graphql_repo_to_record(gql_node(1, "new-owner/arbkit", stars=15, forks=2, description=self.ARB_DESC))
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

    def test_no_pass_lists_another_repo_under_a_curated_name_when_the_curated_repo_is_gone(self):
        """When no repo has the curated id any more and another repo has the curated name, nothing lists that repo in
        the curated repo's place: not search, not a seed list's link to the name, and not the curated pass, which
        warns that the entry needs updating (#44)."""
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
        self.assertEqual(by_id.ids, [1])
        self.assertIn(["foo/bar"], fake.queries, "the seed list's link should have been looked up")
        self.assertIn("::warning::Curated name foo/bar now belongs to another repo", log.getvalue())

    def test_a_record_under_a_curated_name_that_isnt_the_curated_repo_is_left_out(self):
        """A record saved under a curated name with another repo's id isn't listed on a run that can't look the
        curated repo up by id: not from the saved data, and not by the curated pass, which warns (#44)."""
        data = {
            "Risk Modeling": [saved_record("foo/bar", id=2, description=self.ARB_DESC)],
            "Backtesting": [saved_record("owner/engine", id=5)],
        }
        table = {"foo/bar": gql_node(2, "foo/bar", description=self.ARB_DESC),
                 "owner/engine": gql_node(5, "owner/engine")}
        by_id = FakeRestById({1: 500})
        with mock.patch.object(ur.requests, "get", by_id), contextlib.redirect_stderr(io.StringIO()) as log:
            final, _ = self.run_collect(data, {"foo/bar": {"category": "Risk Modeling", "id": 1}}, [],
                                        self.TOKEN_HEADERS, table,
                                        rest={"foo/bar": ur.graphql_repo_to_record(table["foo/bar"])})
        listed = [(cat, r["full_name"]) for cat, repos in final.items() for r in repos]
        self.assertEqual(listed, [("Backtesting", "owner/engine")])
        self.assertEqual(by_id.ids, [1])
        self.assertIn("lookup by id failed for foo/bar (id 1)", log.getvalue())
        self.assertIn("::warning::Curated name foo/bar now belongs to another repo", log.getvalue())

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
                rest={self.SEED: ur.graphql_repo_to_record(other)},
                skip_search=False,
            )
        listed = [(cat, r["full_name"], r["id"]) for cat, repos in final.items() for r in repos]
        self.assertEqual(listed, [("Source Lists", "seed/awesome-quant-legacy", 1)])
        self.assertEqual(readmes, [])
        self.assertIn(f"::warning::Seed list {self.SEED} now belongs to another repo", log.getvalue())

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

    def run_seed_pass(self, readme, data, table=None, arxiv="", pinned=(), scholar=None, huggingface=None):
        """Run collect_repositories() with discovery on: search finds nothing, and one seed list links `readme`.

        `arxiv` is the feed arXiv's API answers with, and `pinned` the arXiv ids in data/pinned_papers.txt.
        With `scholar`, Google Scholar is searched too: it answers each of SCHOLAR_KEYWORDS with a
        scholar_result() for each name in scholar[keyword], or with nothing. `huggingface`, a
        FakeHuggingFace, answers requests to Hugging Face; by default, each one answers 404.
        Returns the final lists, the GraphQL fake, and the URL of every GET request. The run's log is left
        in self.seed_pass_log.
        """
        urls = []
        huggingface = huggingface or FakeHuggingFace()

        def get(url, timeout=None, params=None):
            urls.append(url)
            if url.startswith("https://huggingface.co/"):
                return huggingface(url, params=params, timeout=timeout)
            if not url.startswith("https://export.arxiv.org/"):
                raise AssertionError(f"unexpected HTTP GET: {url}")
            response = ur.requests.Response()
            response.status_code = 200
            response._content = (arxiv or arxiv_feed()).encode("utf-8")
            return response

        def fetch_readme_text(owner, repo, headers):
            # With the run's token, as the seed pass's other GitHub requests are made (#56).
            self.assertEqual(headers, self.TOKEN_HEADERS)
            return readme

        seed_meta = {"full_name": self.SEED, "html_url": f"https://github.com/{self.SEED}", "default_branch": "main",
                     "description": "A curated list of quant trading resources", "stargazers_count": 900}
        keys = {"GITHUB_TOKEN": "test-token", "SERPAPI_KEY": "test-serpapi-key" if scholar else None}
        with (
            mock.patch.object(ur, "get_api_key", keys.get),
            mock.patch.object(ur, "search_repositories", lambda query, headers: []),
            mock.patch.object(ur, "fetch_readme_text", fetch_readme_text),
            mock.patch.object(ur, "fetch_huggingface_search", lambda query, is_dataset=False: []),
            mock.patch.object(ur, "fetch_serpapi_scholar",
                              lambda query, api_key: [scholar_result(name) for name in scholar.get(query, [])]),
            mock.patch.object(ur.requests, "get", get),
            contextlib.redirect_stderr(io.StringIO()) as log,
        ):
            final, fake = self.run_collect(data, curated={}, seeds=[f"https://github.com/{self.SEED}"],
                                           headers=self.TOKEN_HEADERS, table=table, rest={self.SEED: seed_meta},
                                           skip_search=False, pinned=pinned,
                                           keywords=self.SCHOLAR_KEYWORDS if scholar else ())
        self.seed_pass_log = log.getvalue()
        return final, fake, urls

    def test_seed_pass_skips_saved_papers_and_models(self):
        """Saved papers and models are found by their page URL, so they aren't looked up again (#28)."""
        saved_paper = {"type": "paper", "source": "arxiv", "full_name": "Saved Paper",
                       "html_url": "https://arxiv.org/abs/2401.00001", "description": "Authors: A. An abstract.",
                       "pushed_at": RECENT_PUSH, "seed_discovered": True}
        saved_dataset = {"type": "huggingface_dataset", "source": "huggingface", "full_name": "quant/ticks",
                         "html_url": "https://huggingface.co/datasets/quant/ticks", "description": "Tick data",
                         "stargazers_count": 10, "downloads": 1000, "pushed_at": RECENT_PUSH}
        readme = "\n".join([
            "http://arxiv.org/abs/2401.00001",  # saved, linked over http
            "https://arxiv.org/abs/2401.00002",
            "https://huggingface.co/datasets/quant/ticks",
            "https://papers.ssrn.com/sol3/papers.cfm?abstract_id=123",
        ])
        final, _, urls = self.run_seed_pass(
            readme,
            {"Research Papers & Articles": [saved_paper], "AI Models & Datasets": [saved_dataset]},
            arxiv=arxiv_feed(("http://arxiv.org/abs/2401.00002v1", "Optimal Execution")),
            huggingface=FakeHuggingFace(api={"datasets/quant/ticks": hf_item("quant/ticks", 10, 1000)}),
        )
        # The saved dataset is looked up once, as every saved one is refreshed, and the seed pass doesn't look
        # it up again. Listed, its card is read (#33).
        self.assertEqual(urls, [
            "https://huggingface.co/api/datasets/quant/ticks",
            "https://export.arxiv.org/api/query?id_list=2401.00002&max_results=1",
            "https://huggingface.co/datasets/quant/ticks/raw/main/README.md",
        ])
        listed = sorted((cat, r["html_url"]) for cat, repos in final.items() for r in repos)
        self.assertEqual(listed, [
            ("AI Models & Datasets", "https://huggingface.co/datasets/quant/ticks"),
            ("Research Papers & Articles", "https://arxiv.org/abs/2401.00001"),
            ("Research Papers & Articles", "https://arxiv.org/abs/2401.00002"),
            ("Source Lists", f"https://github.com/{self.SEED}"),
        ])
        new_paper = next(r for r in final["Research Papers & Articles"] if r["html_url"].endswith("2401.00002"))
        self.assertTrue(new_paper["seed_discovered"])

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

    def test_seed_pass_looks_repos_up_with_graphql(self):
        """Repos linked from a seed list are looked up together with GraphQL, not with a REST request each (#28)."""
        readme = "\n".join([
            "https://github.com/new/engine",
            "https://github.com/New/Engine",  # the same repo, looked up once
            "https://github.com/old/name",  # renamed to new/name
            "https://github.com/gone/repo",  # not found
            "https://github.com/tiny/repo",  # too few stars
            "https://github.com/Saved/Engine",  # already listed as saved/engine, so not looked up
        ])
        table = {
            "saved/engine": gql_node(1, "saved/engine"),
            "new/engine": gql_node(2, "new/engine"),
            "old/name": gql_node(3, "new/name"),
            "tiny/repo": gql_node(4, "tiny/repo", stars=5),
        }
        final, fake, urls = self.run_seed_pass(readme, {"Backtesting": [saved_record("saved/engine")]}, table=table)
        # The first query is the refresh of the saved repo and the seed list.
        self.assertEqual(fake.queries[1:], [["gone/repo", "new/engine", "old/name", "tiny/repo"]])
        self.assertEqual(urls, [])
        listed = sorted((cat, r["full_name"], bool(r.get("seed_discovered")))
                        for cat, repos in final.items() for r in repos)
        self.assertEqual(listed, [
            ("Backtesting", "new/engine", True),
            ("Backtesting", "new/name", True),
            ("Backtesting", "saved/engine", False),
            ("Source Lists", self.SEED, False),
        ])
        self.assertEqual({r.get("type") for r in final["Backtesting"]}, {"github"})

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
        those arXiv doesn't return are reported, whether a list links them or not (#58)."""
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
        self.assertTrue(papers["1706.10059"]["seed_discovered"])
        self.assertNotIn("seed_discovered", papers["1904.00745"])  # no list links it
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


def api_response(status, body=None, headers=None):
    """A requests.Response as the GitHub REST API sends it. Every real response carries a reset time."""
    response = ur.requests.Response()
    response.status_code = status
    response.headers.update({"x-ratelimit-remaining": "4941", "x-ratelimit-reset": str(int(time.time()) + 2835)})
    response.headers.update(headers or {})
    response._content = json.dumps({} if body is None else body).encode("utf-8")
    response.encoding = "utf-8"
    return response


class TestRequestJson(unittest.TestCase):
    """Offline tests for GitHub REST requests and rate limits (#29)."""

    URL = "https://api.github.com/repos/owner/repo"
    SECONDARY = {"message": "You have exceeded a secondary rate limit. Please wait a few minutes before you try again."}

    def setUp(self):
        self.sleeps = []
        for patcher in (
            mock.patch.object(ur.time, "sleep", self.sleeps.append),
            # Any real network call is a test failure.
            mock.patch.object(ur.requests, "get", side_effect=AssertionError("unexpected HTTP GET")),
        ):
            patcher.start()
            self.addCleanup(patcher.stop)

    def request(self, *responses):
        """Call request_json while GitHub answers with `responses` in turn.

        Returns the JSON or the RuntimeError raised, the number of requests made, and the stderr log.
        """
        get = mock.Mock(side_effect=list(responses))
        with mock.patch.object(ur.requests, "get", get), contextlib.redirect_stderr(io.StringIO()) as log:
            try:
                result = ur.request_json(self.URL, {})
            except RuntimeError as exc:
                result = exc
        return result, get.call_count, log.getvalue()

    def test_403_that_is_not_a_rate_limit_fails_at_once(self):
        # GitHub sends a reset time with every response. Before #29, any 403 meant sleeping until that
        # time and asking again, without end, because the same request keeps getting the same 403.
        forbidden = api_response(403, {"message": "Must have push access to view repository collaborators."})
        result, calls, _ = self.request(forbidden)
        self.assertIsInstance(result, RuntimeError)
        self.assertIn("GitHub API error 403: ", str(result))
        self.assertIn("Must have push access", str(result))
        self.assertEqual((calls, self.sleeps), (1, []))

    def test_waits_for_the_reset_when_no_requests_remain(self):
        reset = str(int(time.time()) + 120)
        limited = api_response(403, {"message": "API rate limit exceeded for installation ID 1."},
                               {"x-ratelimit-remaining": "0", "x-ratelimit-reset": reset})
        result, calls, log = self.request(limited, api_response(200, {"full_name": "owner/repo"}))
        self.assertEqual((result, calls), ({"full_name": "owner/repo"}, 2))
        self.assertEqual(len(self.sleeps), 1)
        self.assertAlmostEqual(self.sleeps[0], 121, delta=2)
        self.assertIn(f"GitHub rate limit (403) on {self.URL}; retry 1 of 3 in", log)

    def test_a_reset_time_already_past_waits_one_second(self):
        # The local clock can run ahead of GitHub's, or the window can end while the response is on its way.
        # The wait must not go negative: time.sleep() raises ValueError for that, and the request would fail.
        reset = str(int(time.time()) - 30)
        limited = api_response(403, {"message": "API rate limit exceeded for installation ID 1."},
                               {"x-ratelimit-remaining": "0", "x-ratelimit-reset": reset})
        result, calls, _ = self.request(limited, api_response(200, {"ok": True}))
        self.assertEqual((result, calls, self.sleeps), ({"ok": True}, 2, [1.0]))

    def test_honors_retry_after(self):
        limited = api_response(403, self.SECONDARY, {"retry-after": "30"})
        result, calls, _ = self.request(limited, api_response(200, {"ok": True}))
        self.assertEqual((result, calls, self.sleeps), ({"ok": True}, 2, [31.0]))

    def test_retries_a_429(self):
        # Before #29, a 429 was a plain error, so callers skipped the repo for the day.
        too_many = api_response(429, {"message": "Too Many Requests"})
        result, calls, _ = self.request(too_many, api_response(200, {"ok": True}))
        self.assertEqual((result, calls, self.sleeps), ({"ok": True}, 2, [61.0]))

    def test_backs_off_on_a_secondary_rate_limit_and_gives_up(self):
        limited = api_response(403, self.SECONDARY)
        result, calls, _ = self.request(*[limited] * 10)
        self.assertIsInstance(result, RuntimeError)
        self.assertIn("secondary rate limit", str(result))
        self.assertEqual(calls, ur.REST_ATTEMPTS)
        self.assertEqual(self.sleeps, [61.0, 121.0, 241.0])

    def test_a_long_wait_is_capped(self):
        result, _, _ = self.request(api_response(429, {}, {"retry-after": "86400"}), api_response(200, {}))
        self.assertEqual((result, self.sleeps), ({}, [ur.MAX_RATE_LIMIT_WAIT + 1.0]))

    def test_other_errors_are_not_retried(self):
        result, calls, _ = self.request(api_response(404, {"message": "Not Found"}))
        self.assertIn("GitHub API error 404: ", str(result))
        self.assertEqual((calls, self.sleeps), (1, []))

    def test_fetch_repo_metadata_skips_a_repo_that_answers_403(self):
        blocked = api_response(403, {"message": "Repository access blocked"})
        with (
            mock.patch.object(ur.requests, "get", return_value=blocked),
            contextlib.redirect_stderr(io.StringIO()) as log,
        ):
            self.assertIsNone(ur.fetch_repo_metadata("owner", "repo", {}))
        self.assertIn("Failed metadata: owner/repo — GitHub API error 403", log.getvalue())
        self.assertEqual(self.sleeps, [])


def arxiv_feed(*entries):
    """An answer from arXiv's API: an Atom feed with an entry for each (id URL, title) pair."""
    items = "".join(
        f"<entry><id>{id_url}</id><title>{title}</title><published>2017-06-30T08:31:28Z</published>"
        "<summary>An abstract.</summary><author><name>A. Author</name></author><author><name>B. Author</name></author>"
        "</entry>"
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
            mock.patch.object(ur.requests, "get", side_effect=AssertionError("unexpected HTTP GET")),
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


class TestReadingSeedLists(unittest.TestCase):
    """Offline tests for reading a seed list's README (#56)."""

    def setUp(self):
        self.sleeps = []
        for patcher in (
            mock.patch.object(ur.time, "sleep", self.sleeps.append),
            # Any real network call is a test failure.
            mock.patch.object(ur.requests, "get", side_effect=AssertionError("unexpected HTTP GET")),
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


class TestUnusableDataFiles(unittest.TestCase):
    """A data file that exists but can't be used stops the run before anything is written (#47)."""

    def setUp(self):
        tmp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(tmp_dir.cleanup)
        self.tmp = Path(tmp_dir.name)
        self.files = {
            "README_PATH": self.tmp / "README.md",
            "DATA_PATH": self.tmp / "github_repos.json",
            "CANDIDATES_JSON_PATH": self.tmp / "candidates_to_review.json",
            "CANDIDATES_MD_PATH": self.tmp / "candidates_to_review.md",
            "CURATED_MAPPINGS_PATH": self.tmp / "curated_mappings.json",
            "SEED_SOURCES_PATH": self.tmp / "seed_sources.txt",
        }
        for patcher in (
            *(mock.patch.object(ur, name, path) for name, path in self.files.items()),
            mock.patch.object(ur, "DATA_DIR", self.tmp),
            mock.patch.object(sys, "argv", ["update_readme.py", "--skip-search"]),
            # No token, so the run looks nothing up; any network call fails the test.
            mock.patch.object(ur, "github_headers", lambda: {}),
            mock.patch.object(ur, "fetch_repo_metadata", side_effect=AssertionError("unexpected REST lookup")),
            mock.patch.object(ur.requests, "get", side_effect=AssertionError("unexpected HTTP GET")),
            mock.patch.object(ur.requests, "post", side_effect=AssertionError("unexpected HTTP POST")),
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


if __name__ == "__main__":
    unittest.main()
