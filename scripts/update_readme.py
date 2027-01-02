#!/usr/bin/env python3
"""
Auto-update README.md for awesome-quant.

Usage:
    python scripts/update_readme.py

Optional:
    GITHUB_TOKEN=ghp_xxx python scripts/update_readme.py

The script refreshes the metadata of previously listed repositories, searches
GitHub for new ones, filters candidates, groups them into quant-related
categories, and rewrites README.md. It uses the repo's README.md, data/ and
api_keys.json whatever folder it's run from.
"""

from __future__ import annotations

import argparse
import base64
import datetime as dt
import functools
import html
import json
import os
import sys
import time
import re
import xml.etree.ElementTree as ET
from collections.abc import Container, Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any, NoReturn
from urllib.parse import quote, quote_plus, urlparse

# The repo root. The run's files are found from it, whatever folder the run starts in (#37). It also goes on
# sys.path, for the imports from the scripts package below when this file is run as a script, which puts only its
# own folder there (#45).
REPO_ROOT = Path(__file__).resolve().parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

# Auto-detect local .venv site-packages if available
_venv_lib = REPO_ROOT / ".venv" / "lib"
if _venv_lib.exists():
    for _p in _venv_lib.glob("python*/site-packages"):
        if _p.is_dir() and str(_p) not in sys.path:
            sys.path.insert(0, str(_p))

import requests

from scripts.classify import classify_repo, is_domain_relevant, mentions, repo_keyword_text
from scripts.engine_table import TABLE_SECTION, Engine, engine_table, parse_engines
from scripts.github_metadata import (
    GITHUB_API, fetch_repo_by_id, fetch_repo_metadata, fetch_repos_graphql, github_id_key, is_github_record,
    refresh_github_records, request_json, star_count, update_record,
)
from scripts.language_page import PAGE_NAME, generate_language_page, language_badges
from scripts.papers import arxiv_description, paper_entry_text, scholar_description
from scripts.text_utils import CUSTOM_LICENSE, NO_LICENSE, clean_text, heading_anchor, license_name, quoted_description

README_PATH = REPO_ROOT / "README.md"
# The page of the README's repos by language, which its language badges link to (#15).
LANGUAGES_PATH = REPO_ROOT / PAGE_NAME
DATA_DIR = REPO_ROOT / "data"
DATA_PATH = DATA_DIR / "github_repos.json"
CURATED_MAPPINGS_PATH = DATA_DIR / "curated_mappings.json"
# The claims of the table that compares backtesting engines (#15).
ENGINES_PATH = DATA_DIR / "backtesting_engines.json"
CANDIDATES_JSON_PATH = DATA_DIR / "candidates_to_review.json"
CANDIDATES_MD_PATH = DATA_DIR / "candidates_to_review.md"
SEED_SOURCES_PATH = DATA_DIR / "seed_sources.txt"
# Papers that Research Papers & Articles never cuts, by arXiv id (#58).
PINNED_PAPERS_PATH = DATA_DIR / "pinned_papers.txt"
# Google Scholar search keywords: each run searches four of them, picked by the date.
SCHOLAR_KEYWORDS_PATH = DATA_DIR / "scholar_keywords.txt"
CONFIG_PATH = REPO_ROOT / "api_keys.json"

INTERNAL_CATEGORIES = {
    "Candidates to Review",
}

# api_keys.json is read once, the first time get_api_key() needs a key that isn't in the environment. So importing
# this file, or running it with --help, reads no keys (#37).
@functools.cache
def load_config() -> dict[str, str]:
    if CONFIG_PATH.exists():
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except json.JSONDecodeError as exc:
            print(f"Warning: Failed to parse {CONFIG_PATH}: {exc}", file=sys.stderr)
    return {}

def get_api_key(service: str) -> str | None:
    token = os.getenv(service)
    if token:
        return token
    return load_config().get(service)

# A repo, model or dataset name in a GitHub or Hugging Face link: letters, digits, ".", "-" and "_", not
# ending in ".". So the ")" closing a markdown link isn't part of it, and nor is a full stop ending a
# sentence (#36).
LINKED_NAME = r"[A-Za-z0-9_.-]*[A-Za-z0-9_-]"
GITHUB_REPO_RE = re.compile(
    rf"https?://github\.com/([A-Za-z0-9_.-]+)/({LINKED_NAME})"
)
# The first path segment of github.com pages that aren't repos, such as github.com/features/codespaces
# (#36). No GitHub account has any of these names.
GITHUB_NON_REPO_PAGES = frozenset({
    "about", "apps", "collections", "enterprise", "features", "login", "marketplace", "orgs", "pricing",
    "settings", "site", "sponsors", "topics",
})
# A paper's abstract, PDF or HTML page, from arxiv.org or www.arxiv.org (#36). Digits right after the id
# mean it was mistyped, so it isn't read as another paper's id.
ARXIV_RE = re.compile(
    r"https?://(?:www\.)?arxiv\.org/(?:abs|pdf|html)/(\d{4}\.\d{4,5})(?!\d)"
)
# arXiv's API takes many ids per request, and its terms ask for no more than one request every three
# seconds: https://info.arxiv.org/help/api/tou.html
ARXIV_API = "https://export.arxiv.org/api/query"
ARXIV_BATCH_SIZE = 50
ARXIV_REQUEST_INTERVAL = 3.0  # seconds
ARXIV_ID_RE = re.compile(r"\d{4}\.\d{4,5}")  # arXiv's current ids, YYMM.NNNN or YYMM.NNNNN
ARXIV_ENTRY_ID_RE = re.compile(r"arxiv\.org/abs/(\d{4}\.\d{4,5})(?:v\d+)?$")  # e.g. http://arxiv.org/abs/1706.10059v2
HUGGINGFACE_RE = re.compile(
    rf"https?://huggingface\.co/([A-Za-z0-9_.-]+/{LINKED_NAME})"
)
HUGGINGFACE_DATASET_RE = re.compile(
    rf"https?://huggingface\.co/datasets/([A-Za-z0-9_.-]+/{LINKED_NAME})"
)

# GitHub matches every word of a query against a repo's name, description and topics, so each word narrows the
# search: with "quantitative finance" or "research" added, 16 of these queries found nothing (#69). Keep a query
# to a phrase or a few words, and add a word only to keep out another field's repos: "value at risk" portfolio
# leaves out safe reinforcement learning, which uses the phrase too. Check what a query finds before committing it.
CATEGORIES: dict[str, list[str]] = {
    "Research Frameworks": [
        'quant research framework stars:>100 fork:false archived:false',
        '"quantitative finance" framework stars:>100 fork:false archived:false',
        '"quantitative trading framework" stars:>50 fork:false archived:false',
    ],
    "Backtesting": [
        'backtesting trading Python stars:>500 fork:false archived:false',
        'backtest quantitative finance stars:>200 fork:false archived:false',
        'event driven backtesting trading stars:>100 fork:false archived:false',
    ],
    "Simulation & Synthetic Data": [
        'financial synthetic data stars:>20 fork:false archived:false',
        'market simulation trading stars:>20 fork:false archived:false',
    ],
    "Performance Analytics & Attribution": [
        '"performance attribution" stars:>10 fork:false archived:false',
        'portfolio performance analytics stars:>20 fork:false archived:false',
    ],
    "Alpha Research": [
        'alpha research quantitative trading stars:>50 fork:false archived:false',
        '"formulaic alpha" stars:>200 fork:false archived:false',
        'stock factor model quantitative stars:>50 fork:false archived:false',
    ],
    "Statistical Arbitrage": [
        'statistical arbitrage python stars:>20 fork:false archived:false',
        'pairs trading quantitative stars:>20 fork:false archived:false',
    ],
    "Event-Driven Trading": [
        'event driven trading stars:>20 fork:false archived:false',
        'earnings "trading bot" stars:>20 fork:false archived:false',
    ],
    "Market Making & Liquidity Provision": [
        'market making strategy stars:>20 fork:false archived:false',
        '"avellaneda stoikov" stars:>150 fork:false archived:false',
    ],
    "Time Series Analysis & Econometrics": [
        'econometrics python stars:>20 fork:false archived:false',
        'time series analysis finance stars:>20 fork:false archived:false',
    ],
    "Factor Investing & Smart Beta": [
        '"smart beta" stars:>20 fork:false archived:false',
        '"factor investing" stars:>20 fork:false archived:false',
    ],
    "Fixed Income & Credit Models": [
        '"yield curve" stars:>20 fork:false archived:false',
        '"credit risk" model stars:>20 fork:false archived:false',
    ],
    "Foreign Exchange (FX) & Commodities": [
        '"fx trading" stars:>20 fork:false archived:false',
        '"commodity futures" stars:>20 fork:false archived:false',
    ],
    "Portfolio Optimization": [
        'portfolio optimization quantitative finance stars:>100 fork:false archived:false',
        'mean variance optimization Python stars:>50 fork:false archived:false',
        'risk parity portfolio optimization stars:>50 fork:false archived:false',
    ],
    "Financial Visualization & Dashboards": [
        'financial data visualization Python stars:>50 fork:false archived:false',
        'quantitative finance dashboard stars:>20 fork:false archived:false',
    ],
    "Risk Modeling": [
        'risk model portfolio stars:>20 fork:false archived:false',
        '"value at risk" portfolio stars:>20 fork:false archived:false',
        '"risk management" finance stars:>50 fork:false archived:false',
    ],
    "Derivatives & Options Pricing": [
        'options pricing Python stars:>50 fork:false archived:false',
        '"implied volatility" stars:>100 fork:false archived:false',
    ],
    "Market Microstructure": [
        'market microstructure trading stars:>20 fork:false archived:false',
        'limit order book research stars:>20 fork:false archived:false',
        'order book imbalance trading stars:>20 fork:false archived:false',
        # Transaction cost analysis and market impact had a section of their own until #15 merged it into this one
        # Exact phrases: with "finance" or "quantitative" added, these searches found nothing (#67)
        '"transaction cost analysis" stars:>10 fork:false archived:false',
        '"market impact" stars:>10 fork:false archived:false',
    ],
    "Execution and HFT": [
        '"high frequency trading" framework stars:>50 fork:false archived:false',
        'trade execution algorithm stars:>20 fork:false archived:false',
        '"optimal execution" stars:>20 fork:false archived:false',
    ],
    "Hardware Acceleration (FPGA & GPU)": [
        'fpga high frequency trading stars:>10 fork:false archived:false',
        'gpu quantitative finance stars:>10 fork:false archived:false',
    ],
    "Brokerage & Exchange APIs (Execution Frameworks)": [
        'algorithmic trading broker api stars:>50 fork:false archived:false',
    ],
    "Machine Learning for Trading": [
        'machine learning trading Python stars:>500 fork:false archived:false',
        '"deep learning" trading stars:>100 fork:false archived:false',
        'reinforcement learning trading stars:>100 fork:false archived:false',
    ],
    "Reinforcement Learning for Trading": [
        'finrl stars:>100 fork:false archived:false',
    ],
    "Financial NLP (Traditional)": [
        'financial sentiment analysis nlp stars:>20 fork:false archived:false',
        '"financial sentiment" stars:>20 fork:false archived:false',
    ],
    "Crypto Quant": [
        '"crypto quant" stars:>20 fork:false archived:false',
        'cryptocurrency backtesting trading stars:>100 fork:false archived:false',
        'defi backtest stars:>20 fork:false archived:false',
    ],
    "DeFi & MEV": [
        'mev maximal extractable value stars:>20 fork:false archived:false',
        '"impermanent loss" stars:>20 fork:false archived:false',
    ],
    "Data and Feeds": [
        'market data Python trading stars:>100 fork:false archived:false',
        'financial data API Python stars:>100 fork:false archived:false',
        'limit order book data stars:>20 fork:false archived:false',
    ],
    "Alternative Data & Web Scraping": [
        '"alternative data" stars:>20 fork:false archived:false',
        'financial web scraper stars:>20 fork:false archived:false',
    ],
    "Time-Series Databases & Data Infrastructure": [
        'time series database trading stars:>20 fork:false archived:false',
    ],
    "Research Papers & Articles": [],
    "Academic Resources": [
        'quantitative finance course stars:>50 fork:false archived:false',
        '"quantitative finance" book stars:>50 fork:false archived:false',
        'algorithmic trading course stars:>50 fork:false archived:false',
    ],
    "LLM / AI Agents for Finance": [],
    "Quantum Finance": [
        'quantum computing finance stars:>10 fork:false archived:false',
        '"quantum finance" stars:>10 fork:false archived:false',
    ],
    "Utilities": [
        'technical indicators Python stars:>500 fork:false archived:false',
        'trading indicators Python stars:>100 fork:false archived:false',
        'finance Python library stars:>500 fork:false archived:false',
    ],
    "Source Lists": [],
    "Candidates to Review": [],
    "AI Models & Datasets": [],
}

# The README groups its sections under these seven pillars, in this order, each with its sections in the order given
# (#15). Every section in CATEGORIES but Candidates to Review is in exactly one. Only the README's headings and
# contents follow the pillars: the searches, the sections repos are sorted into and the saved data follow CATEGORIES.
PILLARS: dict[str, list[str]] = {
    "Core Engines & Platforms": [
        "Research Frameworks",
        "Backtesting",
        "Simulation & Synthetic Data",
        "Execution and HFT",
        "Hardware Acceleration (FPGA & GPU)",
        "Brokerage & Exchange APIs (Execution Frameworks)",
        "Utilities",
    ],
    "Alpha, Strategies & Microstructure": [
        "Alpha Research",
        "Statistical Arbitrage",
        "Event-Driven Trading",
        "Market Making & Liquidity Provision",
        "Factor Investing & Smart Beta",
        "Market Microstructure",
    ],
    "Modern AI & Foundation Models": [
        "Machine Learning for Trading",
        "Reinforcement Learning for Trading",
        "Financial NLP (Traditional)",
        "LLM / AI Agents for Finance",
        "AI Models & Datasets",
        "Time Series Analysis & Econometrics",
    ],
    "Asset Class Specialties & Pricing": [
        "Derivatives & Options Pricing",
        "Fixed Income & Credit Models",
        "Foreign Exchange (FX) & Commodities",
        "Crypto Quant",
        "DeFi & MEV",
    ],
    "Portfolio Construction & Risk Management": [
        "Portfolio Optimization",
        "Risk Modeling",
        "Performance Analytics & Attribution",
    ],
    "Market Data & Infrastructure": [
        "Data and Feeds",
        "Alternative Data & Web Scraping",
        "Time-Series Databases & Data Infrastructure",
        "Financial Visualization & Dashboards",
    ],
    "Research, Papers & Career": [
        "Research Papers & Articles",
        "Academic Resources",
        "Quantum Finance",
        "Source Lists",
    ],
}

NEGATIVE_KEYWORDS = {
    "casino",
    "gambling",
    "forex signal",
    "telegram signal",
    "binary option",
    "martingale",
    "guaranteed profit",
    "get rich",
    "pump",
    "terms of service",
    "terms of use",
    "human resource",
    "human resources",
    "hr analytics",
    "attrition rate",
    "portfolio project",
    "resume project",
}

CATEGORY_LIMIT = 20
# Sections with more places than CATEGORY_LIMIT. Source Lists' 20 seed lists are never cut (#30), so it gets 20
# places on top of them, for lists that are curated or found by search (#51). Market Microstructure took in
# Transaction Cost Analysis (TCA) & Market Impact, and the 3 places its entries filled. Academic Resources took in
# Interview / Learning, and the place its one entry filled (#15).
LONGER_CATEGORIES = {
    "Research Papers & Articles": 50,
    "Source Lists": 40,
    "Market Microstructure": CATEGORY_LIMIT + 3,
    "Academic Resources": CATEGORY_LIMIT + 1,
}
QUERY_RESULT_LIMIT = 15
MIN_STARS = 20
MAX_DAYS_SINCE_PUSH = 3650
# A GitHub repo's score gains SEED_LIST_BOOST for each seed list that links it, counting at most SEED_LISTS_COUNTED
# lists, so a repo that several lists link ranks above one that only one list links. The cap keeps a little-known
# repo that many lists link from passing far better-starred ones (#42).
SEED_LIST_BOOST = 150.0
SEED_LISTS_COUNTED = 4
# A GitHub repo nobody has pushed to for STALE_AFTER_DAYS (five years) is stale, unless STALE_SEED_LISTS seed lists
# link it. A section's places go to repos that aren't stale first, so a stale repo keeps its place only if no other
# repo is left to take it (#42). MAX_DAYS_SINCE_PUSH leaves out older repos, but not curated ones.
STALE_AFTER_DAYS = 1825
STALE_SEED_LISTS = 2
# Google Scholar results take at most 10 of Research Papers & Articles' 50 places. Each run's results
# replace the last run's, unless it finds none, and a saved one is dropped 30 days after it was found (#32).
SCHOLAR_LIMIT = 10
SCHOLAR_MAX_AGE_DAYS = 30
# Hugging Face models and datasets have no stars: one is listed with 5 likes, or 500 downloads in the last
# 30 days, the count Hugging Face reports (#33).
HF_MIN_LIKES = 5
HF_MIN_DOWNLOADS = 500
# The fields asked of Hugging Face's API: a models search sends no date unless it's asked for one (#33).
# A dataset has no pipeline_tag (its task), and asking for one is refused.
HF_DATASET_FIELDS = ("likes", "downloads", "lastModified")
HF_MODEL_FIELDS = HF_DATASET_FIELDS + ("pipeline_tag",)
# Text Hugging Face's model and dataset card templates start with, which describes no model or dataset.
HF_CARD_TEMPLATE_TEXT = ("model card has been automatically generated", "aims to be a base template")
# Card lines that aren't prose: headings, tables, HTML, quotes, list items and rules.
CARD_MARKUP_RE = re.compile(r"[#|<>]|[-*+] |\d+[.)] |[-*_ ]+$")

def github_headers() -> dict[str, str]:
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "awesome-quant-updater",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    token = get_api_key("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return headers


def search_repositories(query: str, headers: dict[str, str]) -> list[dict[str, Any]]:
    encoded = quote(query)
    url = f"{GITHUB_API}/search/repositories?q={encoded}&sort=stars&order=desc&per_page={QUERY_RESULT_LIMIT}"
    data = request_json(url, headers)
    return data.get("items", [])


def load_seed_sources() -> list[str]:
    if not SEED_SOURCES_PATH.exists():
        return []
    return [
        line.strip()
        for line in SEED_SOURCES_PATH.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.strip().startswith("#")
    ]


def load_pinned_papers() -> list[str]:
    """arXiv ids of the papers in data/pinned_papers.txt, which Research Papers & Articles never cuts (#58).

    One id per line, and anything after "#" is a comment. A line that isn't an arXiv id is reported and skipped.
    """
    if not PINNED_PAPERS_PATH.exists():
        return []
    ids = []
    for number, line in enumerate(PINNED_PAPERS_PATH.read_text(encoding="utf-8").splitlines(), 1):
        entry = line.split("#", 1)[0].strip()
        if not entry:
            continue
        if ARXIV_ID_RE.fullmatch(entry):
            ids.append(entry)
        else:
            print(f"Skipping line {number} of {PINNED_PAPERS_PATH}: {entry!r} isn't an arXiv id", file=sys.stderr)
    return ids


def normalize_github_repo_url(url: str) -> str | None:
    match = GITHUB_REPO_RE.search(url)
    if not match or match.group(1).lower() in GITHUB_NON_REPO_PAGES:
        return None
    owner, repo = match.group(1), match.group(2)
    repo = repo.removesuffix(".git")
    return f"https://github.com/{owner}/{repo}"


def repo_api_path(repo_url: str) -> tuple[str, str] | None:
    normalized = normalize_github_repo_url(repo_url)
    if not normalized:
        return None
    parsed = urlparse(normalized)
    parts = parsed.path.strip("/").split("/")
    if len(parts) < 2:
        return None
    return parts[0], parts[1]


def arxiv_url(arxiv_id: str) -> str:
    """The abstract page an arXiv paper is listed under."""
    return f"https://arxiv.org/abs/{arxiv_id}"


def huggingface_url(hf_id: str, is_dataset: bool = False) -> str:
    """The page a Hugging Face model or dataset is listed under."""
    return f"https://huggingface.co/datasets/{hf_id}" if is_dataset else f"https://huggingface.co/{hf_id}"


def arxiv_entry_to_record(entry: ET.Element, arxiv_id: str) -> dict[str, Any]:
    """Convert an entry of the arXiv API's Atom feed into a paper record."""
    ns = {'atom': 'http://www.w3.org/2005/Atom'}
    title_elem = entry.find('atom:title', ns)
    title = title_elem.text.replace('\n', ' ').strip() if title_elem is not None else "Unknown Title"
    authors = []
    for author in entry.findall('atom:author', ns):
        name_elem = author.find('atom:name', ns)
        if name_elem is not None and name_elem.text:
            authors.append(name_elem.text)

    pub_elem = entry.find('atom:published', ns)
    published = pub_elem.text[:10] if pub_elem is not None else "N/A"

    sum_elem = entry.find('atom:summary', ns)
    desc = sum_elem.text.replace('\n', ' ').strip() if sum_elem is not None else ""
    # Shorten description if too long
    if len(desc) > 300:
        desc = desc[:297] + "..."

    return {
        "type": "paper",
        "source": "arxiv",
        "full_name": title,
        "html_url": arxiv_url(arxiv_id),
        "description": arxiv_description(authors, desc),
        "pushed_at": published + "T00:00:00Z" if published != "N/A" else None,
        "authors": authors
    }


def fetch_arxiv_papers(arxiv_ids: Iterable[str]) -> dict[str, dict[str, Any]]:
    """Look arXiv papers up by id, ARXIV_BATCH_SIZE to a request, and return {id: record} for those arXiv has.

    Requests are ARXIV_REQUEST_INTERVAL seconds apart. Ids not in arXiv's current form are skipped. A failed
    request is reported and skipped, so its papers are looked up again on the next run.
    """
    ids = sorted({arxiv_id for arxiv_id in arxiv_ids if ARXIV_ID_RE.fullmatch(arxiv_id)})
    ns = {"atom": "http://www.w3.org/2005/Atom"}
    papers: dict[str, dict[str, Any]] = {}
    for start in range(0, len(ids), ARXIV_BATCH_SIZE):
        if start:
            time.sleep(ARXIV_REQUEST_INTERVAL)
        batch = ids[start:start + ARXIV_BATCH_SIZE]
        # max_results defaults to 10, which would drop the rest of a batch.
        url = f"{ARXIV_API}?id_list={','.join(batch)}&max_results={len(batch)}"
        try:
            response = requests.get(url, timeout=30)
            response.raise_for_status()
            entries = ET.fromstring(response.text).findall("atom:entry", ns)
        except Exception as exc:
            print(f"Failed arXiv lookup of {len(batch)} papers: {exc}", file=sys.stderr)
            continue
        for entry in entries:
            # arXiv leaves out ids it doesn't have, and gives each paper's id with its version.
            match = ARXIV_ENTRY_ID_RE.search(entry.findtext("atom:id", "", ns).strip())
            if match and match.group(1) in batch:
                papers[match.group(1)] = arxiv_entry_to_record(entry, match.group(1))
    return papers


def without_key(text: str, key: str) -> str:
    """`text` with `key` replaced by ***, as given and as URL-encoded.

    SerpApi takes its key in the request URL, and requests' connection errors quote that URL (#32).
    """
    return text.replace(key, "***").replace(quote_plus(key), "***")


def fetch_serpapi_scholar(query: str, api_key: str) -> list[dict[str, Any]]:
    url = "https://serpapi.com/search"
    params = {
        "engine": "google_scholar",
        "q": query,
        "api_key": api_key,
        "num": 5
    }
    try:
        response = requests.get(url, params=params, timeout=30)
        if response.status_code == 200:
            data = response.json()
            return data.get("organic_results", [])
        elif response.status_code == 401:
            print("SerpApi Error: Invalid API key.", file=sys.stderr)
        else:
            body = without_key(response.text, api_key)[:200]
            print(f"SerpApi Error {response.status_code}: {body}", file=sys.stderr)
    except Exception as exc:
        print(f"Failed SerpApi: {query} — {without_key(str(exc), api_key)}", file=sys.stderr)
    return []


def is_expired_scholar_result(paper: dict[str, Any]) -> bool:
    """True for a Google Scholar result found SCHOLAR_MAX_AGE_DAYS or more days ago (#32).

    Results saved before found_at was saved have no date, and count as expired.
    """
    return paper.get("source") == "scholar" and days_since(paper.get("found_at")) >= SCHOLAR_MAX_AGE_DAYS


def add_scholar_results(
    papers: dict[str, dict[str, Any]], seen: set[str], results_by_keyword: list[tuple[str, list[dict[str, Any]]]]
) -> None:
    """List this run's Google Scholar results in place of the saved ones, at most SCHOLAR_LIMIT of them (#32).

    `papers` is Research Papers & Articles by URL, and `results_by_keyword` holds what each keyword's
    search returned, best first. The places go to each keyword's best result, then each one's second,
    and so on. A link that's already listed is skipped. Saved results' links aren't in `seen`, so a saved
    result that's found again is listed again. If the searches found nothing, the saved results stay
    until they expire.
    """
    if not any(results for _, results in results_by_keyword):
        return
    for url in [url for url, paper in papers.items() if paper.get("source") == "scholar"]:
        del papers[url]
    found_at = dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    in_turn = sorted(
        ((rank, keyword, result) for keyword, results in results_by_keyword for rank, result in enumerate(results)),
        key=lambda item: item[0],
    )
    listed = 0
    for _, keyword, result in in_turn:
        if listed == SCHOLAR_LIMIT:
            break
        link = result.get("link")
        if not link or link in seen:
            continue
        pub_info = result.get("publication_info", {}).get("summary", "")
        papers[link] = {
            "type": "paper",
            "source": "scholar",
            "search_keyword": keyword,
            "full_name": result.get("title", "Unknown Title"),
            "html_url": link,
            "description": scholar_description(pub_info, result.get("snippet", "")),
            "pushed_at": None,
            "found_at": found_at,
        }
        seen.add(link)
        listed += 1



def huggingface_record(hf_id: str, item: dict[str, Any], is_dataset: bool) -> dict[str, Any]:
    """A record for a Hugging Face model or dataset, from its item in Hugging Face's API.

    Its description is left empty: it comes from the card, which is read only if the entry is listed (#33).
    A model's pipeline_tag (its task, such as text-classification) is kept apart, for the README to label.
    """
    return {
        "type": "huggingface_dataset" if is_dataset else "huggingface",
        "source": "huggingface",
        "full_name": item.get("id") or hf_id,
        "html_url": huggingface_url(hf_id, is_dataset),
        "description": "",
        "pipeline_tag": item.get("pipeline_tag"),
        "stargazers_count": item.get("likes", 0),
        "downloads": item.get("downloads", 0),
        "pushed_at": item.get("lastModified"),
    }


def huggingface_fields(is_dataset: bool) -> dict[str, list[str]]:
    """Query parameters that ask Hugging Face's API for the fields a record is made from (#33)."""
    return {"expand[]": list(HF_DATASET_FIELDS if is_dataset else HF_MODEL_FIELDS)}


def fetch_huggingface_metadata(hf_id: str, is_dataset: bool = False) -> dict[str, Any] | None:
    api_url = f"https://huggingface.co/api/datasets/{hf_id}" if is_dataset else f"https://huggingface.co/api/models/{hf_id}"
    try:
        response = requests.get(api_url, params=huggingface_fields(is_dataset), timeout=15)
        if response.status_code == 200:
            return huggingface_record(hf_id, response.json(), is_dataset)
    except Exception as exc:
        print(f"Failed HF: {hf_id} — {exc}", file=sys.stderr)
    return None

def fetch_huggingface_search(query: str, is_dataset: bool = False) -> list[dict[str, Any]]:
    """The five most-downloaded models (or datasets) Hugging Face's search finds for `query`, as records with `query`
    as their search keyword, which holds them to the domain check in is_bad_repo() (#15)."""
    api_url = "https://huggingface.co/api/datasets" if is_dataset else "https://huggingface.co/api/models"
    params = {
        "search": query,
        "sort": "downloads",
        "direction": "-1",
        "limit": 5,
        **huggingface_fields(is_dataset),
    }
    try:
        response = requests.get(api_url, params=params, timeout=15)
        if response.status_code == 200:
            return [dict(huggingface_record(item.get("id"), item, is_dataset), search_keyword=query)
                    for item in response.json()]
    except Exception as exc:
        print(f"Failed HF Search: {query} — {exc}", file=sys.stderr)
    return []


def refresh_huggingface_records(records: list[dict[str, Any]]) -> None:
    """Look saved Hugging Face models and datasets up again, a request each, so their likes, downloads, task and
    date stay current (#33).

    A record whose lookup fails, or that Hugging Face no longer serves, keeps its saved data. The rest of a
    record is kept: its search keyword, its seed mark, and its description, which comes from its card.
    """
    saved = [repo for repo in records if repo.get("source") == "huggingface" and repo.get("full_name")]
    refreshed = 0
    for repo in saved:
        fresh = fetch_huggingface_metadata(repo["full_name"], is_dataset=repo.get("type") == "huggingface_dataset")
        time.sleep(1.0)
        if fresh:
            for key in ("stargazers_count", "downloads", "pipeline_tag", "pushed_at"):
                repo[key] = fresh[key]
            repo["stars"] = fresh["stargazers_count"]  # which save_data() falls back to when there are no likes
            repo.pop("_cached", None)
            refreshed += 1
    if saved:
        print(f"Refreshed {refreshed} of {len(saved)} saved Hugging Face models and datasets", file=sys.stderr)


def card_summary(card: str) -> str:
    """The first paragraph of prose in a Hugging Face model's or dataset's card (its README.md), or "" (#33).

    The YAML header, HTML comments, code, headings, tables, HTML, quotes and lists are skipped, and so are
    paragraphs of fewer than 6 words, such as a lone link, and the text of Hugging Face's card templates.
    A paragraph that leads into a list keeps only its full sentences. Links keep their text, images and
    markup are dropped, and a summary over 300 characters is cut at a word. Only the first 32,768
    characters after the YAML header are read.
    """
    lines = card.lstrip("\ufeff").split("\n")
    if lines[0].strip() == "---":  # the YAML header, which lists a dataset's columns, so it can be long
        end = next((i for i, line in enumerate(lines[1:], 1) if line.strip() == "---"), len(lines))
        lines = lines[end + 1:]
    # Only the start of the rest is read: the time to parse it grows with the square of its size.
    lines = re.sub(r"<!--.*?-->", "", "\n".join(lines)[:32_768], flags=re.S).split("\n")
    paragraph: list[str] = []
    in_code = False
    for line in lines + [""]:
        stripped = line.strip()
        fence = stripped.startswith(("```", "~~~"))
        if in_code:
            in_code = not fence  # a fence ends the code
            continue
        if paragraph and stripped and set(stripped) <= set("=-"):
            paragraph = []  # the paragraph was a heading, underlined
            continue
        if stripped and not fence and not CARD_MARKUP_RE.match(stripped) and not line.startswith(("    ", "\t")):
            paragraph.append(stripped)
            continue
        in_code = fence  # a fence starts code, and ends the paragraph like any line that isn't prose
        summary = " ".join(strip_card_markup(" ".join(paragraph)).split())
        paragraph = []
        if summary.endswith(":"):  # it leads into a list
            summary = summary[: max(summary.rfind(". "), summary.rfind("! "), summary.rfind("? ")) + 1]
        if len(summary.split()) >= 6 and not any(template in summary.lower() for template in HF_CARD_TEMPLATE_TEXT):
            return summary if len(summary) <= 300 else summary[:297].rsplit(" ", 1)[0] + "..."
    return ""


def strip_card_markup(text: str) -> str:
    """A card's paragraph without its images, links, tags and emphasis marks, or "" if they're nested deeper
    than prose needs. Entities are decoded first and the strips repeated until nothing changes: clean_text()
    decodes entities again for the README, where a tag or link must not come back (#33)."""
    for _ in range(3):
        stripped = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", html.unescape(text))  # images and badges
        stripped = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", stripped)  # links keep their text
        stripped = re.sub(r"<[A-Za-z/!?][^>]*>", "", stripped)  # tags, comments, autolinks; not "p < 0.05"
        stripped = stripped.replace("**", "").replace("__", "").replace("`", "")
        if stripped == text:
            return text
        text = stripped
    return ""


def fetch_huggingface_card_summary(hf_id: str, is_dataset: bool = False) -> str | None:
    """Summarize a Hugging Face model's or dataset's card with card_summary() (#33).

    A card that isn't there, or that can't be read without signing in (a gated or private repo), gives "".
    A request that fails gives None.
    """
    try:
        response = requests.get(f"{huggingface_url(hf_id, is_dataset)}/raw/main/README.md", timeout=15)
        if response.status_code == 200:
            return card_summary(response.text)
        if response.status_code in (401, 404):
            return ""
        print(f"Failed HF card: {hf_id} — HTTP {response.status_code}", file=sys.stderr)
    except Exception as exc:
        print(f"Failed HF card: {hf_id} — {exc}", file=sys.stderr)
    return None


def describe_huggingface_entries(grouped: dict[str, list[dict[str, Any]]]) -> None:
    """Describe each listed Hugging Face model and dataset by its card, a request each (#33).

    Only the entries left after the cut are read. One whose card can't be fetched keeps its saved description.
    """
    for repos in grouped.values():
        for repo in repos:
            if repo.get("source") != "huggingface":
                continue
            is_dataset = repo.get("type") == "huggingface_dataset"
            summary = fetch_huggingface_card_summary(repo.get("full_name") or "", is_dataset)
            time.sleep(1.0)
            if summary is not None:
                repo["description"] = summary


def fetch_readme_text(owner: str, repo: str, headers: dict[str, str]) -> str:
    """Return a repo's README, whatever its file is called, or "" if it can't be read.

    GitHub's readme endpoint returns the file the repo page shows, from the default branch, so a list
    whose README is Readme.md or README.rst is read too (#56). A README that can't be read is reported,
    since the list then adds no links.
    """
    try:
        data = request_json(f"{GITHUB_API}/repos/{owner}/{repo}/readme", headers)
        if data.get("encoding") != "base64":
            # Such as a file over 1 MB, which GitHub's contents API sends without its content.
            raise ValueError(f"content isn't base64 (encoding {data.get('encoding')!r})")
        return base64.b64decode(data["content"]).decode("utf-8", errors="replace")
    except Exception as exc:
        print(f"Failed README: {owner}/{repo} — {exc}", file=sys.stderr)
        return ""


def extract_links(markdown_text: str) -> list[tuple[str, str, str]]:
    """Returns the (type, url, id) tuples of the links, each once: the GitHub links in the order they appear, then the
    arXiv ones, then the Hugging Face ones. Not a set, whose order changes with Python's hash seed: the seed pass
    lists the repos in this order, and exactly tied ones keep it in their section."""
    links: dict[tuple[str, str, str], None] = {}
    for match in GITHUB_REPO_RE.finditer(markdown_text):
        normalized = normalize_github_repo_url(match.group(0))
        if normalized:
            owner, repo = match.group(1), match.group(2)
            repo = repo.removesuffix(".git")
            links[("github", normalized, f"{owner}/{repo}")] = None

    for match in ARXIV_RE.finditer(markdown_text):
        links[("arxiv", match.group(0), match.group(1))] = None

    for match in HUGGINGFACE_DATASET_RE.finditer(markdown_text):
        hf_id = match.group(1)
        links[("huggingface_dataset", match.group(0), hf_id)] = None

    for match in HUGGINGFACE_RE.finditer(markdown_text):
        hf_id = match.group(1)
        prefix = hf_id.split("/")[0]
        if prefix in ("datasets", "spaces", "docs", "blog", "tasks", "pricing", "models"):
            continue
        links[("huggingface", match.group(0), hf_id)] = None

    return list(links)


def parse_date(value: str | None) -> dt.datetime | None:
    if not value:
        return None
    try:
        parsed = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=dt.timezone.utc)
        return parsed
    except ValueError:
        return None


def days_since(value: str | None) -> int:
    parsed = parse_date(value)
    if parsed is None:
        return 99999
    now = dt.datetime.now(dt.UTC)
    return max(0, (now - parsed).days)


def stop_on_unusable_file(path: Path, problem: str) -> NoReturn:
    """Stop the run because a data file exists but can't be used (#47).

    Carrying on without what the file holds would build a shorter or misfiled list, save it over
    the saved data and report success. The ::error:: line shows on the GitHub Actions run's page.
    """
    message = f"Can't use {path}: {problem}. Fix the file or restore it from git history; nothing was written."
    print(f"::error::{message}", file=sys.stderr)
    raise RuntimeError(message)


def read_json_file(path: Path) -> Any:
    """Parse a JSON data file, stopping the run if it can't be read or isn't valid JSON."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:  # ValueError covers JSONDecodeError and UnicodeDecodeError
        stop_on_unusable_file(path, str(exc))


def load_curated_mappings() -> tuple[dict[str, str], dict[str, dict[str, Any]], dict[str, int]]:
    """Loads curated mappings from data/curated_mappings.json.

    A missing file means no mappings. A file that can't be read, or isn't a mapping, stops the run:
    without the mappings, curated repos would be misfiled, or dropped by the thresholds they skip.
    An entry's optional "id" is GitHub's id for the repo (`gh api repos/OWNER/NAME --jq .id`), which
    a rename doesn't change. It ties the curated name to that repo, so another repo that takes the
    name isn't listed in its place (#44). An id that isn't a positive whole number is ignored, with a warning.

    Returns:
        category_map: {repo_full_name.lower(): target_category}
        seed_metadata: {repo_full_name.lower(): repo_dict_with_metadata}
        repo_ids: {repo_full_name.lower(): github_repo_id}
    """
    if not CURATED_MAPPINGS_PATH.exists():
        return {}, {}, {}
    data = read_json_file(CURATED_MAPPINGS_PATH)
    if not isinstance(data, dict):
        stop_on_unusable_file(CURATED_MAPPINGS_PATH, "expected a mapping of repo names to categories")
    category_map = {}
    seed_metadata = {}
    repo_ids = {}
    for key, val in data.items():
        norm_key = key.strip().lower()
        if isinstance(val, str):
            category_map[norm_key] = val
        elif isinstance(val, dict):
            category = val.get("category")
            if category:
                category_map[norm_key] = category
            if val.get("html_url") or val.get("stars") is not None:
                seed_metadata[norm_key] = val
            repo_id = val.get("id")
            if isinstance(repo_id, int) and not isinstance(repo_id, bool) and repo_id > 0:
                repo_ids[norm_key] = repo_id
            elif repo_id is not None:
                print(f"::warning::{CURATED_MAPPINGS_PATH}: {key} has the id {repo_id!r}, which isn't a GitHub "
                      "repo id; it's ignored", file=sys.stderr)
    return category_map, seed_metadata, repo_ids


def load_engines() -> list[Engine]:
    """The engines the table at the top of Backtesting compares, from data/backtesting_engines.json (#15).

    A missing file means no table. Like the other data files (#47), one that can't be read, or that isn't what
    engine_table.parse_engines takes, stops the run: carrying on would publish the README without the table, or
    with a claim that has no source. The run reads it first, before its searches.

    Each engine gets the id of its curated entry. The table finds the engine by that id, as the run finds a curated
    repo (#44), so the engine keeps its row when GitHub renames its repo and the README lists it under the new name.
    """
    if not ENGINES_PATH.exists():
        return []
    data = read_json_file(ENGINES_PATH)
    _, _, repo_ids = load_curated_mappings()
    try:
        return parse_engines(data, repo_ids)
    except ValueError as exc:
        stop_on_unusable_file(ENGINES_PATH, str(exc))


BLACKLISTED_REPOS = {
    # Generic Deep Learning & Machine Learning Frameworks
    "pytorch/pytorch",
    "tensorflow/tensorflow",
    "jax-ml/jax",
    "keras-team/keras",
    "scikit-learn/scikit-learn",
    "ray-project/ray",
    "lutzroeder/netron",
    "christoschristofidis/awesome-deep-learning",
    "gorgonia/gorgonia",
    "pa-m/sklearn",
    # Generic Data Science, Math & Computing
    "numpy/numpy",
    "pandas-dev/pandas",
    "duckdb/duckdb",
    "pola-rs/polars",
    "sympy/sympy",
    "plotly/plotly.py",
    "scipy/scipy",
    "facebook/prophet",
    "gopherdata/gophernotes",
    "rocketlaunchr/dataframe-go",
    "runmat-org/runmat",
    "montanaflynn/stats",
    "go-echarts/go-echarts",
    "xlwings/xlwings",
    "unslothai/hyperlearn",
    # Generic Web Crawlers, Servers & Networking
    "gocolly/colly",
    "iohao/ionet",
    "go-training/training",
    "tudorelu/tudorials",
    "carlos8f/zenbrain",
    "cerlymarco/medium_notebook",
    # Generic Non-Quant Awesome Lists
    "sindresorhus/awesome",
    "vinta/awesome-python",
    "fffaraz/awesome-cpp",
    "bayandin/awesome-awesomeness",
    "rigtorp/awesome-modern-cpp",
    "qinwf/awesome-r",
    "oxnr/awesome-analytics",
    "t3chnoboy/awesome-awesome-awesome",
    # Trading Apps Without Quant Research, Found by the FX Search (#69)
    "adaptiveconsulting/reactivetradercloud",
    "webtoknow/fx-trading-app",
    # A Keyword-Stuffed Bot With a Telegram Link, Found by the Crypto Quant Search (#69)
    "yeahrb/cex-option-futures-crypto-quant-algorithm-trading-bot",
    # This List Itself, Which the Rules File Under Source Lists. Its Id Is in BLACKLISTED_REPO_IDS Too
    "ernie55ernie/awesome-quant",
    # A Website for Engineering Trade Studies, Filed Under Execution and HFT by "Execution" in Its Name
    "stephengineer/trade-study-execution-and-analysis",
    # Judged and Left Out of Candidates to Review, Where No Section Rule Files Them (#15):
    # Sends Each Day's Stock Picks From 7 Fixed Rules to a Chat Group, and Never Tests the Rules on Past Data
    "sngyai/sequoia-x",
    # One Trader's Live Futures System, Tied to Its Own Database, Not a Framework for Researching Strategies
    "timercrack/trader",
    # A Personal Web App That Screens Stocks and Funds by Fixed Rules, Without Testing Them on Past Data
    "axiaoxin-com/investool",
    # Its Release Is From 2019, and Its Tick and Bar Handling Calls DataFrame.append(), Which pandas 2 Removed
    "ranaroussi/qtpylib",
    # Its README Says It's No Longer Maintained. Last Pushed in 2020
    "quantfans/quantdigger",
    # A Client for One Company's Windows Service That Operates Brokers' Trading Apps, and of No Use Without It
    "sinall/strategyease-python-sdk",
}

# GitHub ids of repos to leave out under any name. When GitHub renames or transfers a repo, a search finds it under its
# new name, which BLACKLISTED_REPOS doesn't hold, but its id stays the same (#44).
BLACKLISTED_REPO_IDS = {
    1249219853,  # this list itself, ernie55ernie/awesome-quant
}


def has_taken_curated_name(repo: dict[str, Any], curated_ids: Mapping[str, int] | None) -> bool:
    """True for a GitHub repo under a curated name whose id isn't the one curated for it: another repo took the name.

    GitHub lets a new repo take a renamed repo's old name, so the name alone doesn't say it's the curated repo (#44).
    """
    curated_id = (curated_ids or {}).get((repo.get("full_name") or "").strip().lower())
    return curated_id is not None and github_id_key(repo) is not None and repo["id"] != curated_id


def curate_by_id(
    repo: dict[str, Any], curated: dict[str, str], curated_names: Mapping[int, str], curated_ids: dict[str, int],
    seen: Container[str],
) -> bool:
    """Curate a GitHub repo under its current name when it has a curated id, so a run that finds it under a name its
    entry doesn't use still treats it as curated (#44).

    data/curated_mappings.json keeps a renamed or transferred repo's old name. The run's other ways to tie the new name
    to the entry are lookups: of the old name, in the refresh and in the curated pass, and of the curated id, when
    another repo has taken the name. On a run where those lookups fail, the repo's id still says it's the curated
    repo: the id saved with its new name, or the one a search or a seed list finds under that name. Without this, that
    run would treat the repo as uncurated: the checks the curated treatment skips could drop it, the classifier could
    file it in another section or in Candidates to Review, and a full section could cut it. `curated_names` maps each
    curated id to its entry's lower-case name.

    The name is curated with its id, in `curated_ids`, so a repo that has taken it isn't treated as curated
    (has_taken_curated_name()). A name stays as it is when it's curated already: an entry of its own keeps it. Nor is
    the name of a record the refresh kept as saved because another repo has the name now ("_name_reused") curated.
    Nor one another record has claimed this run, in `seen`: that record may be another repo's, saved under the name
    before this repo took it, and pinning is by name. Returns True when it curates the name.
    """
    name = (repo.get("full_name") or "").strip().lower()
    curated_name = curated_names.get(repo["id"]) if github_id_key(repo) else None
    if (name and curated_name in curated and name not in curated and name not in seen
            and not repo.get("_name_reused")):
        curated[name] = curated[curated_name]
        curated_ids[name] = repo["id"]
        return True
    return False


def is_bad_repo(
    repo: dict[str, Any], curated: dict[str, str] | None = None, curated_ids: Mapping[str, int] | None = None
) -> bool:
    full_name = (repo.get("full_name") or "").strip().lower()

    # Tier 1: Explicit blacklist, mostly of general-purpose programming / ML libraries
    if full_name in BLACKLISTED_REPOS:
        return True
    # ...and the GitHub repos it holds by id, which keeps them out after a rename or a transfer
    if github_id_key(repo) and repo["id"] in BLACKLISTED_REPO_IDS:
        return True

    # Papers are exempt from GitHub-specific repo thresholds
    if repo.get("type") == "paper" or repo.get("source") in ("arxiv", "scholar"):
        return False

    # Curated ground truth overrides the negative keywords and the star / push thresholds. A repo that took a
    # curated name from the repo curated under it is left out, so no pass lists it in that repo's place (#44).
    if curated and full_name in curated:
        return has_taken_curated_name(repo, curated_ids)

    # Hugging Face models and datasets need likes or downloads instead of GitHub's thresholds (#33)
    if repo.get("source") == "huggingface" or repo.get("type") in ("huggingface", "huggingface_dataset"):
        likes = repo.get("stargazers_count") or 0
        if likes < HF_MIN_LIKES and (repo.get("downloads") or 0) < HF_MIN_DOWNLOADS:
            return True
        # A search result has to pass the domain check too. Hugging Face's search matches a keyword inside longer
        # words, so "SABR model" found mmaluchnick/sabrina-carpenter-flux-model, a text-to-image model of a singer.
        # The check reads the id, and once the entry is saved, its card's summary too: the card is read only for
        # listed entries. A seed list's links don't need it: the list is about finance, and the id is all the
        # check could read when the seed pass finds one (#15).
        return bool(repo.get("search_keyword")) and not is_domain_relevant(repo, curated)

    if mentions(repo_keyword_text(repo), *NEGATIVE_KEYWORDS):
        return True

    desc = clean_text(repo.get("description"))
    if len(desc) > 1000:
        return True
    if repo.get("archived") or repo.get("fork"):
        return True
    stars = star_count(repo)
    if stars < MIN_STARS:
        return True
    if repo.get("pushed_at") and days_since(repo.get("pushed_at")) > MAX_DAYS_SINCE_PUSH:
        return True

    # Tier 2: Domain relevance validation check
    if not is_domain_relevant(repo, curated):
        return True

    return False


def repo_score(repo: dict[str, Any]) -> float:
    if repo.get("source") == "huggingface":
        downloads = repo.get("downloads", 0) or 0
        likes = repo.get("stargazers_count", 0) or 0
        pushed_days = days_since(repo.get("pushed_at"))  # no date counts as old, not as new (#33)
        recency_score = max(0.0, 1.0 - pushed_days / MAX_DAYS_SINCE_PUSH)
        return float((downloads * 0.1) + (likes * 2.0) + (recency_score * 200.0))

    if repo.get("type") == "paper":
        # Papers don't have stars. Give them a baseline score so they can be sorted by recency
        pushed_days = days_since(repo.get("pushed_at")) if repo.get("pushed_at") else 0
        recency_score = max(0.0, 1.0 - pushed_days / MAX_DAYS_SINCE_PUSH)
        boost = 200.0 if repo.get("source") == "scholar" else 0.0
        return 500.0 + recency_score * 100.0 + boost

    forks = repo.get("forks_count") or repo.get("forks") or 0
    stars = star_count(repo)
    open_issues = repo.get("open_issues_count") or 0
    pushed_days = days_since(repo.get("pushed_at"))
    recency_score = max(0.0, 1.0 - pushed_days / MAX_DAYS_SINCE_PUSH)
    # Each seed list that links a repo vouches for it, however the run found the repo (#42).
    boost = SEED_LIST_BOOST * min(len(repo.get("seed_sources") or ()), SEED_LISTS_COUNTED)

    return (
        stars * 1.0
        + forks * 2.0
        + recency_score * 500.0
        + boost
        - open_issues * 0.1
    )


def load_saved_records(path: Path) -> list[dict[str, Any]]:
    """Load records saved by a previous run ({category: [records]} or a plain list).

    A missing file loads as empty, for the first run. A file that can't be read, or has any other
    shape, stops the run. Each record is marked "_cached" until its metadata is refreshed in this run.
    """
    if not path.exists():
        return []
    saved = read_json_file(path)
    groups = list(saved.values()) if isinstance(saved, dict) else [saved]
    if not all(isinstance(group, list) and all(isinstance(record, dict) for record in group) for group in groups):
        stop_on_unusable_file(path, "expected a list of records, or categories that each hold a list of records")
    records = [record for group in groups for record in group]
    for record in records:
        record["_cached"] = True
    return records


def load_seed_repo_names() -> set[str]:
    """Lower-cased owner/repo names of the seed lists in data/seed_sources.txt."""
    names: set[str] = set()
    for url in load_seed_sources():
        parsed = repo_api_path(url)
        if parsed:
            names.add(f"{parsed[0]}/{parsed[1]}".lower())
    return names


def seed_link_key(link_type: str, link_id: str) -> str:
    """The page a seed list's link leads to, which a listed record has as its html_url, in lower case (#42)."""
    if link_type == "github":
        url = f"https://github.com/{link_id}"
    elif link_type == "arxiv":
        url = arxiv_url(link_id)
    else:
        url = huggingface_url(link_id, is_dataset=link_type == "huggingface_dataset")
    return url.lower()


def resource_key(repo: dict[str, Any]) -> str:
    """One resource's key across runs: a GitHub repo's id, which survives renames, or else its page in lower case."""
    return github_id_key(repo) or (repo.get("html_url") or "").strip().lower()


def update_seed_sources(
    grouped: dict[str, dict[str, dict[str, Any]]],
    links: Mapping[str, set[str]],
    seed_lists: set[str],
    read_lists: set[str],
    saved: Mapping[str, Iterable[str]],
    renamed: Mapping[str, str],
) -> None:
    """Set each record's "seed_sources": the lower-case owner/name of every seed list that links it, sorted (#42).

    `links` maps each link in the lists read in this run, by seed_link_key(), to the lists that have it. A GitHub
    repo's links count under each of its names: `renamed` maps an old lower-case owner/name to the new one.
    `seed_lists` are the lists in data/seed_sources.txt, and `read_lists` those whose README this run read. A list
    the run didn't read, because its README couldn't be fetched or the seed pass didn't run, keeps the links the last
    run saved (`saved`, by resource_key()), so a failed request doesn't cost a repo its place for a day. A list that
    isn't in data/seed_sources.txt any more counts for nothing. A record kept under another repo's name for another
    lookup ("saved_under_taken_name") counts only those saved lists: its name and link were the other repo's when it
    was kept, so the lists that link them may link that repo (#44).
    """
    unread = seed_lists - read_lists
    old_names: dict[str, set[str]] = {}
    for old_name, new_name in renamed.items():
        old_names.setdefault(new_name, set()).add(old_name)
    for repos in grouped.values():
        for repo in repos.values():
            keys = {(repo.get("html_url") or "").strip().lower()}
            if is_github_record(repo):
                name = (repo.get("full_name") or "").strip().lower()
                keys |= {seed_link_key("github", each) for each in old_names.get(name, set()) | {name}}
            sources = {seed_list for seed_list in saved.get(resource_key(repo), ()) if seed_list in unread}
            if not repo.get("saved_under_taken_name"):
                for key in keys:
                    sources |= links.get(key, set())
            repo["seed_sources"] = sorted(sources)


def drop_huggingface_copies(grouped: dict[str, dict[str, dict[str, Any]]]) -> dict[str, dict[str, dict[str, Any]]]:
    """Keep the best-scored of Hugging Face models (or datasets) that have one name under different owners,
    such as copies of one trading-agent dataset uploaded by several accounts (#33).

    Names are compared without the owner, case or punctuation. Entries are matched by URL, so run this
    after dedupe_repositories().
    """
    best: dict[tuple[Any, str], tuple[str, float]] = {}
    for repos in grouped.values():
        for url, repo in repos.items():
            if repo.get("source") != "huggingface":
                continue
            name = (repo.get("full_name") or "").rsplit("/", 1)[-1]
            key = (repo.get("type"), re.sub(r"[\W_]+", "", name.lower()))
            score = repo_score(repo)
            if key not in best or score > best[key][1]:
                best[key] = (url, score)
    kept = {url for url, _ in best.values()}
    return {
        category: {url: repo for url, repo in repos.items() if repo.get("source") != "huggingface" or url in kept}
        for category, repos in grouped.items()
    }


def dedupe_repositories(grouped: dict[str, dict[str, dict[str, Any]]]) -> dict[str, dict[str, dict[str, Any]]]:
    """Keep one record per resource across all categories.

    GitHub repos are matched by numeric id, which survives renames and transfers, falling back
    to the lower-cased full name; other resources are matched by URL. A record fetched in this
    run wins over one loaded from saved data, then a public category wins over an internal one.
    """
    name_to_id: dict[str, int] = {}
    for repos in grouped.values():
        for repo in repos.values():
            if github_id_key(repo):
                name_to_id[(repo.get("full_name") or "").strip().lower()] = repo["id"]

    def identity(repo: dict[str, Any]) -> str:
        if is_github_record(repo):
            name = (repo.get("full_name") or "").strip().lower()
            repo_id = repo["id"] if github_id_key(repo) else name_to_id.get(name)
            if repo_id is not None:
                return f"github-id:{repo_id}"
            if name:
                return f"github:{name}"
        url = (repo.get("html_url") or "").strip().lower()
        return f"url:{url}" if url else f"object:{id(repo)}"

    def rank(category: str, repo: dict[str, Any]) -> tuple[bool, bool]:
        return (not repo.get("_cached"), category not in INTERNAL_CATEGORIES)

    chosen: dict[str, tuple[str, str, dict[str, Any]]] = {}
    for category, repos in grouped.items():
        for url, repo in repos.items():
            key = identity(repo)
            if key not in chosen or rank(category, repo) > rank(chosen[key][0], chosen[key][2]):
                chosen[key] = (category, url, repo)

    deduped: dict[str, dict[str, dict[str, Any]]] = {category: {} for category in grouped}
    for category, url, repo in chosen.values():
        deduped[category][url] = repo
    return deduped


def is_stale(repo: dict[str, Any]) -> bool:
    """True for a GitHub repo nobody has pushed to for STALE_AFTER_DAYS, unless STALE_SEED_LISTS seed lists link it
    (#42). A repo without a push date isn't stale: its date is missing, not old."""
    return (is_github_record(repo) and bool(repo.get("pushed_at"))
            and days_since(repo.get("pushed_at")) > STALE_AFTER_DAYS
            and len(repo.get("seed_sources") or ()) < STALE_SEED_LISTS)


def finalize_categories(
    grouped: dict[str, dict[str, dict[str, Any]]], curated: dict[str, str], pinned_papers: Iterable[str] = (),
    curated_sections: Mapping[int, str] | None = None,
) -> dict[str, list[dict[str, Any]]]:
    """Sort each category by score, best first, and cut public ones to their limit.

    Sections in LONGER_CATEGORIES are cut to their limit there, other public sections to CATEGORY_LIMIT, and
    Candidates to Review isn't cut. Repos whose lower-case name is in `curated` (#30), GitHub repos in the section
    `curated_sections` gives their id (#44), and papers whose arXiv id is in `pinned_papers` (#58), are never cut:
    the other entries fill the places left, so a section goes past its limit only when more entries than that are
    pinned in it. Each section stays in score order.

    The places that aren't pinned go to repos that aren't stale (is_stale()) first, so a stale repo keeps its place
    only if no other repo is left to take it. A stale repo that would have been listed but loses its place goes to
    Candidates to Review instead, after the others there, as a copy whose "stale_section" names its section (#42).
    """
    pinned_urls = {arxiv_url(arxiv_id) for arxiv_id in pinned_papers}
    curated_sections = curated_sections or {}
    final: dict[str, list[dict[str, Any]]] = {}
    stale: list[dict[str, Any]] = []
    for category, repos_by_url in grouped.items():
        repos = sorted(repos_by_url.values(), key=repo_score, reverse=True)
        if category in INTERNAL_CATEGORIES:
            final[category] = repos
            continue
        limit = LONGER_CATEGORIES.get(category, CATEGORY_LIMIT)
        pinned = [(repo.get("full_name") or "").strip().lower() in curated or repo.get("html_url") in pinned_urls
                  or (github_id_key(repo) is not None and curated_sections.get(repo["id"]) == category)
                  for repo in repos]
        room = max(0, limit - sum(pinned))
        unpinned = [repo for repo, is_pinned in zip(repos, pinned) if not is_pinned]
        # The repos that aren't stale, then the stale ones, each in score order: a sort keeps the order of equal keys.
        placed = {id(repo) for repo in sorted(unpinned, key=is_stale)[:room]}
        stale.extend(dict(repo, stale_section=category) for repo in unpinned[:room] if id(repo) not in placed)
        final[category] = [repo for repo, is_pinned in zip(repos, pinned) if is_pinned or id(repo) in placed]
    if stale:
        final.setdefault("Candidates to Review", []).extend(stale)
    return final


def collect_repositories(skip_search: bool = False) -> dict[str, list[dict[str, Any]]]:
    headers = github_headers()
    curated_map, curated_seeds, curated_ids = load_curated_mappings()
    curated_names = {repo_id: name for name, repo_id in curated_ids.items()}
    pinned_papers = load_pinned_papers()
    # Seed lists always belong in Source Lists, even when seed discovery can't run,
    # so they are never classified into a second category by keyword.
    seed_lists = load_seed_repo_names()
    for seed_name in seed_lists:
        curated_map.setdefault(seed_name, "Source Lists")

    grouped: dict[str, dict[str, dict[str, Any]]] = {
        category: {} for category in CATEGORIES
    }
    grouped["Research Papers & Articles"] = {}
    grouped["AI Models & Datasets"] = {}
    seen: set[str] = set()

    # 0. Seed curated repositories with full metadata directly
    for norm_name, meta in curated_seeds.items():
        category = curated_map.get(norm_name, "Research Frameworks")
        html_url = meta.get("html_url") or f"https://github.com/{meta.get('full_name', norm_name)}"
        meta.setdefault("type", "github")
        if category not in grouped:
            grouped[category] = {}
        grouped[category][html_url] = meta
        seen.add(norm_name)
        seen.add(html_url)

    # 1. Load existing data and candidates, refresh their GitHub metadata, then validate and re-classify
    saved_records: list[dict[str, Any]] = []
    for path in (DATA_PATH, CANDIDATES_JSON_PATH):
        saved_records.extend(load_saved_records(path))
    # Curated keys are looked up too, so a repo curated under an old name keeps its category every run, and so
    # does one curated with its id whose name another repo took (#44).
    saved_records, renamed = refresh_github_records(saved_records, headers, curated_map.keys(), curated_ids)
    # Only a name curated before this loop passes its section on. A name the loop curates is a curated repo's new name,
    # which may be the old name of another repo the refresh found renamed: that repo isn't the curated one (#44).
    curated_before = set(curated_map)
    # The names repos have now: after a rename, or after the refresh looked a record's repo up by its id, which isn't a
    # rename of the record's name, as two records can share a name (#44).
    renamed_to = set(renamed.values()) | {
        (repo.get("full_name") or "").strip().lower() for repo in saved_records if not repo.get("_cached")}
    for old_name, new_name in renamed.items():
        if old_name in curated_before and new_name not in curated_map:
            curated_map[new_name] = curated_map[old_name]
            if old_name in curated_ids:
                # So a repo that has taken the new name isn't treated as curated either (has_taken_curated_name()).
                curated_ids[new_name] = curated_ids[old_name]
        # Seed links and curated keys that use the old name are handled under the new name. Not an old name another
        # repo was renamed to: that's the other repo's name now, which may be a curated repo's new name (#44). A name
        # curated before this loop is, though: the refresh followed it to the curated repo by its curated id, so the
        # curated pass needn't look it up again, to find the other repo and warn about an entry that's been followed.
        if old_name not in renamed_to or old_name in curated_before:
            seen.add(old_name)
    # For update_seed_sources() (#42): the seed lists the last run saved for each resource, and each link in the
    # lists this run reads, by seed_link_key(), with its type, its id and the lists that have it.
    saved_seed_sources = {resource_key(repo): repo.get("seed_sources") or () for repo in saved_records}
    discovered: dict[str, dict[str, Any]] = {}
    read_lists: set[str] = set()
    if not skip_search:
        # Hugging Face needs no token, but only a run that searches looks anything up there (#33).
        refresh_huggingface_records(saved_records)

    saved_descriptions: dict[int, str] = {}  # GitHub repo id -> the description saved for it
    for repo in saved_records:
        if github_id_key(repo) and repo.get("description"):
            saved_descriptions.setdefault(repo["id"], repo["description"])

    def keep_saved_description(meta: dict[str, Any]) -> None:
        """Give `meta`, an answer of this run that may be listed in place of its repo's saved record, the description
        saved for the repo when GitHub has none, as it may be hand-written: the refresh keeps it too, in
        update_record() (#44)."""
        if github_id_key(meta) and not meta.get("description") and meta["id"] in saved_descriptions:
            meta["description"] = saved_descriptions[meta["id"]]

    # The records the refresh updated curate their names by id first: those names and ids are this run's, so another
    # repo's stale record under one of them can't claim it before them (#44).
    refreshed: set[int] = set()  # id() of each record the refresh updated
    fresh_ids: dict[str, int] = {}  # the GitHub id the refresh found under each of their names
    for repo in saved_records:
        if not repo.get("_cached"):
            refreshed.add(id(repo))
            curate_by_id(repo, curated_map, curated_names, curated_ids, seen)
            if github_id_key(repo):
                fresh_ids[(repo.get("full_name") or "").strip().lower()] = repo["id"]
    # A curated repo's record the refresh couldn't update may be stale: it holds its name, its entry's own or one it
    # curates by its id, only until an answer later in the run shows another repo under it (release_stale_claim()).
    provisional: dict[str, dict[str, Any]] = {}  # name -> the record that holds it

    def release_stale_claim(meta: dict[str, Any] | None, *names: str) -> None:
        """Release a name held by a curated repo's record the refresh couldn't update, when `meta`, an answer this run,
        shows another repo under it: under its own name, or under one of `names`, the lower-case names it was looked
        up by. That record and its copies aren't listed: they're stale, and their link opens the other repo. The record
        is held back instead, so its curated repo is looked up by its id if nothing lists it (follow_held_back()). A
        name the record curated isn't curated any more. An entry's own name still is, so the other repo isn't listed in
        the curated repo's place (#44)."""
        if not meta or not github_id_key(meta):
            return
        # In order, not as a set, whose order changes with Python's hash seed: the records released here are looked up
        # in that order, and exactly tied ones keep it in their section.
        for name in dict.fromkeys(((meta.get("full_name") or "").strip().lower(), *names)):
            stale = provisional.get(name)
            if stale is None or stale["id"] == meta["id"]:
                continue
            print(f"  stale record: {name} is repo id {meta['id']} now, not {stale['id']}, so its saved record isn't "
                  "listed", file=sys.stderr)
            del provisional[name]
            if name not in curated_before:
                curated_map.pop(name, None)
                curated_ids.pop(name, None)
            for repos in grouped.values():
                for url, listed in list(repos.items()):
                    if (listed.get("_cached") and github_id_key(listed) and listed["id"] == stale["id"]
                            and (listed.get("full_name") or "").strip().lower() == name):
                        del repos[url]
                        seen.discard(url)
            seen.discard(name)
            seen.discard(stale.get("html_url"))
            held_back.setdefault(stale["id"], stale)

    def list_by_its_own_merits(repo: dict[str, Any]) -> None:
        """List a repo an answer of this run found, as a search result is: in its entry's section if its id is curated
        (curate_by_id()), and otherwise if it passes the checks, in the section the classifier gives it. A record
        listed already under its name or URL keeps its place."""
        keep_saved_description(repo)
        curate_by_id(repo, curated_map, curated_names, curated_ids, seen)
        full_name = (repo.get("full_name") or "").strip().lower()
        html_url = repo.get("html_url")
        if not full_name or not html_url or is_bad_repo(repo, curated_map, curated_ids):
            return
        if full_name in seen or html_url in seen:
            return
        grouped.setdefault(classify_repo(repo, curated_map), {})[html_url] = repo
        seen.add(full_name)
        seen.add(html_url)

    # A saved record of an uncurated repo, under a name the run curates for a curated repo by that repo's id, isn't
    # listed: its link opens the curated repo. The refresh couldn't update it, so its own repo may have moved since,
    # and only listed records are saved. So if it passes the checks on its own, it's kept in Candidates to Review,
    # where it's saved, and the next run looks it up again, by its id when another repo has the name. Not a record
    # under an entry's own name: that's a repo that took the name from the curated repo. Unless the refresh found
    # another repo under the name ("_name_reused"), as after an entry is renamed to a name the record's repo left. The
    # record is saved with its mark ("saved_under_taken_name"), so a run that can't look it up either keeps it again,
    # and the daily job's data test doesn't take it for a record of the repo that has the name (#44).
    entry_names = set(curated_names.values())
    kept_for_lookup: dict[int, dict[str, Any]] = {}  # repo id -> a copy of the record, marked for the candidates log

    def keep_for_lookup(repo: dict[str, Any], displaced: bool = False) -> None:
        """Keep a saved record that isn't listed in Candidates to Review, as above, for the next run's lookup. A record
        `displaced` from its place by an answer of this run that shows another repo under its name (list_in_section()),
        or by the record the refresh updated under its URL, is kept whether or not the run curates the name: the answer
        shows it's stale. So is a record an earlier run kept, which the refresh couldn't update: its name and link were
        another repo's then."""
        name = (repo.get("full_name") or "").strip().lower()
        if (repo.get("_cached") and github_id_key(repo) and repo["id"] not in curated_names and repo.get("html_url")
                and (displaced or repo.get("saved_under_taken_name")
                     or ((name not in entry_names or repo.get("_name_reused"))
                         and has_taken_curated_name(repo, curated_ids)))
                and not is_bad_repo(repo)):
            kept_for_lookup[repo["id"]] = dict(repo, saved_under_taken_name=True)

    # A curated repo's saved record under a name another repo has now, which the refresh couldn't look the repo up by
    # its id for, isn't listed while the run may find the repo under its new name. Nor is one whose name an answer of
    # the run shows to be another repo's (release_stale_claim()). If nothing has listed the repo by the end of the
    # curated pass, it's looked up by its id once more (follow_held_back()). So is the record of a repo curated since an
    # earlier run kept it for another lookup: its name was another repo's then (#44).
    held_back: dict[int, dict[str, Any]] = {}  # curated id -> the record
    followed_again: set[int] = set()
    lookup_failed: dict[int, tuple[str, str, str]] = {}  # curated id -> the warning's subject, the holder, the section
    taken_by_curated: dict[int, str] = {}  # each curated repo found under a name curated for another repo: that name

    def warn_name_curated_for_another(repo_id: int, full_name: str) -> None:
        """Note, once, that GitHub's answer shows a curated repo under a name curated for another repo, so it isn't
        listed under it: the README would pin it in the other entry's place. The run warns once the records are listed,
        naming the record of the repo listed under another name, such as a stale one (#44)."""
        taken_by_curated.setdefault(repo_id, full_name)

    def listed_url(section: str, url: str) -> str:
        """The URL a record is listed under in `section`, if `url` opens the same GitHub page: GitHub's names are
        case-insensitive, and a saved record can spell one another way than GitHub does now. Otherwise `url`, as for
        another site's, whose URLs may tell the cases apart."""
        repos = grouped.get(section, {})
        page = url.lower()
        if url in repos or not page.startswith("https://github.com/"):
            return url
        return next((each for each in repos if each.lower() == page), url)

    def list_in_section(section: str, url: str, record: dict[str, Any]) -> None:
        """List `record`, an answer of this run, in `section` under `url`, in place of a record listed there under the
        same URL, in any case. A saved record of another repo is stale, as it's under the name the answer's repo has
        now: it's kept for the next run's lookup (keep_for_lookup()), so it isn't lost from the saved data (#44)."""
        repos = grouped.setdefault(section, {})
        old_url = listed_url(section, url)
        displaced = repos.get(old_url)
        if (displaced is not None and displaced.get("_cached") and github_id_key(displaced) and github_id_key(record)
                and displaced["id"] != record["id"]):
            keep_for_lookup(displaced, displaced=True)
        if old_url != url:
            del repos[old_url]
        repos[url] = record

    def listed_names(repo_id: int) -> list[str]:
        """The names a GitHub repo is listed under in the README's sections, by its id, sorted."""
        return sorted(repo.get("full_name") or "" for category, repos in grouped.items()
                      if category not in INTERNAL_CATEGORIES for repo in repos.values()
                      if github_id_key(repo) is not None and repo["id"] == repo_id)

    def is_listed(repo_id: int) -> bool:
        return bool(listed_names(repo_id))

    def follow_held_back(repo_id: int, name: str, holder: str = "another repo") -> None:
        """Look up by its id a curated repo whose saved record is held back, or that has none, now that the run has
        found `name`, a curated name or the name the record has, to be another repo's (`holder`). GitHub's answer
        updates the record, or becomes one, as when the refresh follows the id, and the repo is listed in its entry's
        section under its current name; if `name` is curated, the run warns that the entry needs updating. If GitHub has
        no repo with the id any more, the run warns that the entry needs updating or removing. If this lookup fails too,
        list_held_back_records() decides, once the curated pass is over, whether the saved record is listed."""
        followed_again.add(repo_id)
        entry = curated_names[repo_id]
        section = curated_map.get(entry)
        if section is None:
            return
        # Curated for this repo. Not a name the run curates for another repo, or another repo's entry.
        curated_here = curated_ids.get(name) == repo_id
        subject = (f"Curated name {name}" if curated_here
                   else f"{name}, the name the curated repo for {entry} was saved under,")
        try:
            found = fetch_repo_by_id(repo_id, headers)
        except Exception as exc:
            print(f"  lookup by id failed for {name} (id {repo_id}): {exc}", file=sys.stderr)
            # Not listed yet: its name, another repo's now, would keep the curated pass from looking that repo up.
            lookup_failed[repo_id] = (subject, holder, section)
            return
        if found is None:
            print(f"::warning::{subject} now belongs to {holder}, and GitHub has no repo with the curated id "
                  f"{repo_id} any more, so the curated repo isn't listed. Update or remove the entry for {entry} in "
                  "data/curated_mappings.json.", file=sys.stderr)
            return
        # An answer of this run: it releases another record's claim on the name the repo has now.
        release_stale_claim(found)
        new_name = (found.get("full_name") or "").strip().lower()
        url = found.get("html_url")
        if new_name:
            curated_map.setdefault(new_name, section)
            curated_ids.setdefault(new_name, repo_id)
        # The answer updates the saved record, as the refresh's do.
        record = held_back.get(repo_id, {})
        update_record(record, found)
        if new_name == name and is_bad_repo(record, curated_map, curated_ids):
            # It still has the name its record was saved under, which is curated for another repo.
            warn_name_curated_for_another(repo_id, found.get("full_name"))
            return
        if not new_name or not url or is_bad_repo(record, curated_map, curated_ids):
            # Its new name is curated for another repo.
            print(f"::warning::{subject} now belongs to {holder}, and the curated repo for {entry}, repo {repo_id}, "
                  f"now named {found.get('full_name')}, isn't listed: that name is curated for another repo. Update "
                  "the entries in data/curated_mappings.json.", file=sys.stderr)
            return
        list_in_section(section, url, record)
        seen.update({new_name, url})
        if curated_here:
            # As the refresh warns when it follows a curated id.
            print(f"::warning::{subject} now belongs to {holder}, not its curated id {repo_id}, so the entry for "
                  f"{entry} follows repo {repo_id}, now named {found.get('full_name')}. If that's the curated repo, "
                  "update the entry's name in data/curated_mappings.json; if not, correct its id there.",
                  file=sys.stderr)
        else:
            # The name the record was saved under isn't the entry's, so the entry needn't change.
            print(f"  {name} is another repo's now: repo {repo_id}, curated as {entry}, is now named "
                  f"{found.get('full_name')}", file=sys.stderr)

    def list_held_back_records() -> None:
        """List in its entry's section the saved record of each curated repo whose lookup by id failed again, as before
        the refresh could tell, with a warning that its link isn't its own: so a cornerstone renamed upstream
        doesn't go missing and stop the day's update (#44). Not under a name another GitHub repo the README lists has,
        or one the run curates for another repo: that's the repo that has the name now. A name in `seen` that no listed
        record has doesn't count: it's an old name, such as one a seed list links. Nor does a repo in Candidates to
        Review, which the README doesn't show, or a Hugging Face model or dataset with the same name, whose page is
        another. Nor is it listed if the curated pass has listed the repo since, under its new name. This runs once the
        curated pass is over, as the record's name in `seen` would keep that pass from looking the other repo up."""
        for repo_id, (subject, holder, section) in lookup_failed.items():
            names = listed_names(repo_id)
            if names:
                print(f"::warning::{subject} now belongs to {holder}, and the curated repo for "
                      f"{curated_names[repo_id]}, repo {repo_id}, is listed as {', '.join(names)}. If that's its new "
                      "name, update the entry in data/curated_mappings.json.", file=sys.stderr)
                continue
            record = held_back.get(repo_id, {})  # empty if none is saved: then there's nothing to list
            saved_name = (record.get("full_name") or "").strip().lower()
            url = record.get("html_url")
            listed = (bool(saved_name and url) and not has_taken_curated_name(record, curated_ids)
                      and not any((each.get("full_name") or "").strip().lower() == saved_name
                                  for category, repos in grouped.items() if category not in INTERNAL_CATEGORIES
                                  for each in repos.values() if is_github_record(each)))
            if listed:
                grouped.setdefault(section, {})[url] = record
                seen.update({saved_name, url})
            # An earlier run found another repo under a kept record's name, which may be gone since.
            link = "may open another repo, or nothing" if record.get("saved_under_taken_name") else "opens another repo"
            outcome = (f"its saved record is listed, with a link that {link}, until a run finds it"
                       if listed else "it isn't listed")
            print(f"::warning::{subject} now belongs to {holder}, and the lookup of the curated repo by its id, "
                  f"{repo_id}, failed, so {outcome}. If it was renamed, update the entry for {curated_names[repo_id]} "
                  "in data/curated_mappings.json.", file=sys.stderr)

    for repo in saved_records:
        full_name = (repo.get("full_name") or "").strip().lower()
        repo_id = repo["id"] if github_id_key(repo) else None
        kept_before = repo.get("_cached") and repo.get("saved_under_taken_name")
        if kept_before and repo_id not in curated_names:
            # A record an earlier run kept for this lookup, which the refresh couldn't make either: its name and link
            # were another repo's then. It's kept again, not listed, where it could take the place of that repo's
            # record under the same URL, or be dropped under an entry's name (#44).
            keep_for_lookup(repo)
            continue
        if kept_before and curated_ids.get(full_name) == repo_id:
            # Its repo has been curated since, by its id, under this very name: the entry says the name is its own.
            del repo["saved_under_taken_name"]
            kept_before = False
        # The refresh found another repo under the record's name, or an earlier run did, and kept the record for it:
        # the record is stale, and its link opens that repo.
        taken = kept_before or repo.get("_name_reused") or (
            repo.get("_cached") and repo_id is not None and fresh_ids.get(full_name, repo_id) != repo_id)
        if taken and repo_id in curated_names:
            # A curated repo's stale record isn't listed while the run may find the repo: the curated pass looks the
            # curated name up, and the curated id finds the repo (follow_held_back()) (#44).
            held_back.setdefault(repo_id, repo)
            continue
        if repo.get("_cached") and (curate_by_id(repo, curated_map, curated_names, curated_ids, seen) or (
                repo_id is not None and full_name in curated_before and curated_ids.get(full_name) == repo_id)):
            provisional[full_name] = repo
        if repo_id in curated_names and has_taken_curated_name(repo, curated_ids):
            if repo.get("_cached"):
                # A curated repo's stale record under a name the run curates for another repo, as the rename loop does
                # for a curated repo's new name: it's held back too, so the repo is looked up by its id if nothing
                # lists it (#44).
                held_back.setdefault(repo_id, repo)
            else:
                # An answer of this run: the curated repo has the name now, curated for another repo.
                warn_name_curated_for_another(repo_id, repo.get("full_name"))
            continue
        if is_bad_repo(repo, curated_map, curated_ids) or is_expired_scholar_result(repo):
            keep_for_lookup(repo)
            continue
        url = repo.get("html_url")
        if not url:
            continue
        category = classify_repo(repo, curated_map)
        if category not in grouped:
            grouped[category] = {}
        listed = grouped[category].get(listed_url(category, url))
        if repo.get("_cached") and id(listed) in refreshed:
            # A record the refresh couldn't update doesn't replace one it did under the same URL: that one has the name
            # now, and this one may be another repo's, saved before that repo left the name. Then it's kept for the
            # next run's lookup, as when the record the refresh updated comes second (list_in_section()), so its repo
            # isn't lost from the saved data (#44).
            if github_id_key(listed) and github_id_key(repo) and listed["id"] != repo["id"]:
                keep_for_lookup(repo, displaced=True)
            continue
        if id(repo) in refreshed:
            list_in_section(category, url, repo)
        else:
            grouped[category][url] = repo

        if repo.get("type") == "github":
            stars = star_count(repo)
            if stars == 0 or repo.get("stars") == 0 or repo.get("stargazers_count") is None:
                continue
            if full_name:
                seen.add(full_name)
            seen.add(url)
        elif repo.get("source") != "scholar":
            # A saved Scholar result doesn't claim its URL, so the seed pass lists a linked or pinned
            # paper as an arXiv paper, in its place (#32).
            seen.add(url)

    if not skip_search:
        # 2. Search API Discovery
        for category, queries in CATEGORIES.items():
            if not queries:
                continue
            print(f"Collecting: {category}", file=sys.stderr)
            for query in queries:
                try:
                    repos = search_repositories(query, headers)
                except Exception as exc:
                    print(f"  query failed: {query} — {exc}", file=sys.stderr)
                    continue

                for repo in repos:
                    release_stale_claim(repo)
                    list_by_its_own_merits(repo)
                time.sleep(2.5)

        # 3. Seed Sources Discovery
        if not get_api_key("GITHUB_TOKEN"):
            print("Skipping seed source discovery because GITHUB_TOKEN is not set in env or api_keys.json.", file=sys.stderr)
            # The seed pass looks up the pinned papers that aren't saved as arXiv papers in its requests for the papers
            # the lists link (#58). Without it, they're looked up on their own, so one saved as a Scholar result is
            # listed as an arXiv paper in its place before the day's Scholar results replace the saved ones (#61).
            pinned_ids = [arxiv_id for arxiv_id in pinned_papers if arxiv_url(arxiv_id) not in seen]
            print(f"Looking up {len(pinned_ids)} pinned arXiv papers", file=sys.stderr)
            for meta in fetch_arxiv_papers(pinned_ids).values():
                grouped["Research Papers & Articles"][meta["html_url"]] = meta
                seen.add(meta["html_url"])
        else:
            for seed_url in load_seed_sources():
                parsed = repo_api_path(seed_url)
                if not parsed:
                    continue
                owner, repo = parsed
                seed_list = f"{owner}/{repo}".lower()
                print(f"Reading seed source: {owner}/{repo}", file=sys.stderr)
                seed_meta = fetch_repo_metadata(owner, repo, headers)
                if not seed_meta:
                    continue
                keep_saved_description(seed_meta)
                release_stale_claim(seed_meta, seed_list)
                list_id = curated_ids.get(seed_list)
                if has_taken_curated_name(seed_meta, curated_ids) or (
                        list_id is not None and github_id_key(seed_meta) and seed_meta["id"] != list_id):
                    # The curated list was renamed and another repo took this name, or the name it now redirects to
                    # (#44): it isn't the list to read.
                    print(f"::warning::Seed list {owner}/{repo} now belongs to another repo, which isn't listed or "
                          "read in its place. Update or remove it in data/seed_sources.txt and "
                          "data/curated_mappings.json.", file=sys.stderr)
                    continue
                
                # Record the seed source itself, keyed by its canonical URL so it replaces the saved copy
                seed_normalized = f"https://github.com/{owner}/{repo}"
                seed_meta.setdefault("type", "github")
                # A list read by an old name is pinned under its new one too, by its curated id (#44). Another repo's
                # saved record under that name is kept for the next run's lookup, as for a link's answer.
                curate_by_id(seed_meta, curated_map, curated_names, curated_ids, seen)
                list_in_section("Source Lists", seed_meta.get("html_url") or seed_normalized, seed_meta)
                seen.add(seed_list)
                seen.add((seed_meta.get("full_name") or f"{owner}/{repo}").strip().lower())
                seen.add(seed_normalized)

                readme_text = fetch_readme_text(owner, repo, headers)
                if readme_text:
                    read_lists.add(seed_list)
                for link_type, _, link_id in extract_links(readme_text):
                    # Links are matched in lower case, so a list that links a repo twice, in two cases, counts once.
                    key = seed_link_key(link_type, link_id)
                    if key == seed_link_key("github", seed_list):
                        continue  # the list's link to itself
                    item = discovered.setdefault(key, {"type": link_type, "id": link_id, "lists": set()})
                    item["lists"].add(seed_list)
                time.sleep(1.5)

            # Look the linked repos up with GraphQL, 50 to a query, and the linked arXiv papers with arXiv's API,
            # many to a request. Saved papers and models are in `seen` under the page they're listed at, so
            # they aren't looked up again (#28). A name a stale record may hold is, to see which repo has it (#44).
            repo_names = sorted({item["id"].lower() for item in discovered.values() if item["type"] == "github"
                                 and (item["id"].lower() not in seen or item["id"].lower() in provisional)})
            linked_repos = fetch_repos_graphql(repo_names, headers)
            # A list that links a repo by an old name links the repo (#42).
            for name, meta in linked_repos.items():
                new_name = ((meta or {}).get("full_name") or "").lower()
                if new_name and new_name != name:
                    renamed[name] = new_name
                if meta:
                    keep_saved_description(meta)
            found = sum(1 for meta in linked_repos.values() if meta)
            print(f"Looked up {len(repo_names)} GitHub repos linked from seed lists: {found} found, "
                  f"{len(linked_repos) - found} not found, {len(repo_names) - len(linked_repos)} lookups failed",
                  file=sys.stderr)
            arxiv_ids = [item["id"] for item in discovered.values()
                         if item["type"] == "arxiv" and arxiv_url(item["id"]) not in seen]
            # Pinned papers that aren't saved, and that no list links, are looked up in the same requests (#58).
            pinned_ids = [arxiv_id for arxiv_id in pinned_papers
                          if arxiv_url(arxiv_id) not in seen and seed_link_key("arxiv", arxiv_id) not in discovered]
            print(f"Looking up {len(arxiv_ids)} arXiv papers linked from seed lists and {len(pinned_ids)} pinned ones",
                  file=sys.stderr)
            papers = fetch_arxiv_papers(arxiv_ids + pinned_ids)
            for arxiv_id in pinned_ids:
                meta = papers.get(arxiv_id)
                if meta:
                    grouped["Research Papers & Articles"][meta["html_url"]] = meta
                    seen.add(meta["html_url"])

            for item in discovered.values():
                link_type = item["type"]
                link_id = item["id"]

                if link_type == "github":
                    meta = linked_repos.get(link_id.lower())
                    if meta:
                        release_stale_claim(meta, link_id.lower())
                        curate_by_id(meta, curated_map, curated_names, curated_ids, seen)
                    if not meta or is_bad_repo(meta, curated_map, curated_ids):
                        continue
                    meta["type"] = "github"
                    # A curated repo goes to its entry's section, though another record may have claimed its name (#44).
                    category = (curated_map.get(curated_names.get(meta["id"])) if github_id_key(meta) else None
                                ) or classify_repo(meta, curated_map)
                    html_url = meta.get("html_url")
                    list_in_section(category, html_url, meta)
                    seen.add(link_id.lower())
                    # Its current name too, which a link to an old name doesn't give, so the curated pass doesn't look
                    # a repo this pass curated under that name up again.
                    seen.add((meta.get("full_name") or link_id).strip().lower())
                    if html_url:
                        seen.add(html_url)
                elif link_type == "arxiv":
                    meta = papers.get(link_id)
                    if not meta:
                        continue
                    category = "Research Papers & Articles"
                    grouped[category][meta["html_url"]] = meta
                    seen.add(meta["html_url"])
                elif link_type in ("huggingface", "huggingface_dataset"):
                    is_dataset = link_type == "huggingface_dataset"
                    page_url = huggingface_url(link_id, is_dataset)
                    if page_url in seen:
                        continue
                    meta = fetch_huggingface_metadata(link_id, is_dataset=is_dataset)
                    time.sleep(1.0)
                    if not meta or is_bad_repo(meta, curated_map):
                        continue
                    category = "AI Models & Datasets"
                    grouped[category][page_url] = meta
                    seen.add(page_url)

        # 4. Keywords & SerpApi Discovery
        keywords_path = SCHOLAR_KEYWORDS_PATH
        if not keywords_path.exists():
            print(f"Warning: {keywords_path} does not exist.", file=sys.stderr)
            keywords = []
        else:
            with open(keywords_path, "r", encoding="utf-8") as f:
                all_keywords = [line.strip() for line in f if line.strip()]
            if len(all_keywords) > 0:
                day_offset = dt.date.today().toordinal() % max(1, len(all_keywords) // 4)
                start_idx = day_offset * 4
                keywords = all_keywords[start_idx : start_idx + 4]
            else:
                keywords = []

        serpapi_key = get_api_key("SERPAPI_KEY")
        if not serpapi_key:
            print("Skipping SerpApi discovery because SERPAPI_KEY is not set.", file=sys.stderr)
        else:
            results_by_keyword = []
            for kw in keywords:
                print(f"Fetching Google Scholar for: {kw}", file=sys.stderr)
                results_by_keyword.append((kw, fetch_serpapi_scholar(kw, serpapi_key)))
                time.sleep(1.0)
            add_scholar_results(grouped["Research Papers & Articles"], seen, results_by_keyword)


        # 6. Hugging Face Automated Discovery
        if keywords:
            hf_category = "AI Models & Datasets"
            if hf_category in grouped:
                urls_to_remove = []
                for url, repo in grouped[hf_category].items():
                    if repo.get("search_keyword") in keywords:
                        urls_to_remove.append(url)
                for url in urls_to_remove:
                    del grouped[hf_category][url]
                    if url in seen:
                        seen.remove(url)

            for kw in keywords:
                print(f"Fetching Hugging Face for: {kw}", file=sys.stderr)
                models = fetch_huggingface_search(kw, is_dataset=False)
                datasets = fetch_huggingface_search(kw, is_dataset=True)
                for res in models + datasets:
                    link = res.get("html_url")
                    if not link or link in seen or is_bad_repo(res, curated_map):
                        continue
                    grouped[hf_category][link] = res
                    seen.add(link)
                time.sleep(1.0)

    # Ensure any remaining curated repos not found in local data are fetched
    for norm_name, target_cat in list(curated_map.items()):
        if norm_name not in seen and "/" in norm_name:
            owner, repo_name = norm_name.split("/", 1)
            meta = fetch_repo_metadata(owner, repo_name, headers)
            if not meta:
                continue
            keep_saved_description(meta)
            release_stale_claim(meta, norm_name)
            if norm_name not in curated_map:
                # A stale record's name, released for the repo that has it now. That repo is listed by its own merits,
                # as a search result is: the claim may have kept its saved record out (#44).
                meta["type"] = "github"
                list_by_its_own_merits(meta)
                continue
            curated_id = curated_ids.get(norm_name)
            if curated_id is not None and github_id_key(meta) is not None and meta["id"] != curated_id:
                # The name, or the rename it redirects to, is another repo's: one that took the name, and maybe renamed
                # itself since. Had the refresh found the curated repo by its id, this name would be in `seen`: the
                # repo is gone, or that lookup failed or didn't run (#44). A name this run curated by the id isn't an
                # entry's, so the warning names the entry.
                if curated_id not in followed_again and not is_listed(curated_id):
                    # Nothing has listed the curated repo, whether its saved record is held back or none is saved: its
                    # id is the only way left to it.
                    follow_held_back(curated_id, norm_name, f"repo id {meta['id']}")
                    continue
                print(f"::warning::Curated name {norm_name} now belongs to another repo, which isn't listed in its "
                      f"place. Update or remove the entry for {curated_names.get(curated_id, norm_name)} in "
                      "data/curated_mappings.json.", file=sys.stderr)
                continue
            new_name = (meta.get("full_name") or "").strip().lower()
            if new_name and new_name != norm_name:
                # Curated under an old name: keep the curated treatment for the new one, with the curated id, as the
                # refresh's rename loop does, so another repo's record under the new name isn't curated (#44).
                curated_map.setdefault(new_name, target_cat)
                if curated_id is not None:
                    curated_ids.setdefault(new_name, curated_id)
            if is_bad_repo(meta, curated_map, curated_ids):
                if curated_id is not None and has_taken_curated_name(meta, curated_ids):
                    # The curated repo, renamed to a name curated for another repo.
                    warn_name_curated_for_another(curated_id, meta.get("full_name"))
                continue
            meta["type"] = "github"
            html_url = meta.get("html_url") or f"https://github.com/{owner}/{repo_name}"
            list_in_section(target_cat, html_url, meta)
            seen.add(norm_name)
            seen.add(html_url)
            if new_name:
                seen.add(new_name)

    # A curated repo whose saved record is held back, and that nothing has listed, is looked up by its id now, as when
    # the curated pass's lookup of its name failed too, or its record has another name. Such a lookup can hold another
    # curated repo's record back, as an answer of the run, and that repo is looked up in turn (#44).
    followed = True
    while followed:
        followed = False
        for repo_id, record in list(held_back.items()):
            if repo_id not in followed_again and not is_listed(repo_id):
                name = (record.get("full_name") or "").strip().lower()
                if (record.get("saved_under_taken_name") and not record.get("_name_reused")
                        and fresh_ids.get(name, repo_id) == repo_id):
                    # The earlier run that kept the record found the name to be another repo's, not this one.
                    follow_held_back(repo_id, name, "another repo, or did when an earlier run kept that record")
                else:
                    follow_held_back(repo_id, name)
                followed = True
    list_held_back_records()

    # A record listed before its name was curated with an id, later in the run, is another repo's if its id isn't that
    # one: it isn't listed, or pinned, in the curated repo's place. It may be kept in Candidates to Review, as a saved
    # record left out for that earlier is (keep_for_lookup()) (#44).
    for repos in grouped.values():
        for url, repo in list(repos.items()):
            if has_taken_curated_name(repo, curated_ids):
                del repos[url]
                keep_for_lookup(repo)
    candidates = grouped.setdefault("Candidates to Review", {})
    for repo_id, repo in kept_for_lookup.items():
        listed = candidates.get(repo["html_url"])
        if listed is None:
            candidates[repo["html_url"]] = repo
        elif github_id_key(listed) is None or listed["id"] != repo_id:
            # Another repo's record has the URL here, as the record that displaced this one can: a key of its own, so
            # it isn't lost. Dedupe matches GitHub records by id, and the saved data keeps only the records (#44).
            candidates[f"{repo['html_url']}#id={repo_id}"] = repo
    for repo_id, full_name in taken_by_curated.items():
        names = listed_names(repo_id)
        outcome = f"isn't listed under that name, only as {', '.join(names)}" if names else "isn't listed"
        print(f"::warning::The curated repo for {curated_names[repo_id]}, repo {repo_id}, is now named {full_name}, a "
              f"name curated for another repo, so it {outcome}. Update the entries in data/curated_mappings.json.",
              file=sys.stderr)
    # Every record is checked against the lists' links, however it was found: a saved repo, or one the searches
    # found first, counts the lists that link it too, and so does a record kept for another lookup (#42).
    update_seed_sources(grouped, {key: item["lists"] for key, item in discovered.items()}, seed_lists, read_lists,
                        saved_seed_sources, renamed)
    # The one place duplicates are resolved: one entry per repo id (or URL) across all categories.
    # A copy fetched in this run (search, seeds, curated pass) beats a stale saved copy. Then one
    # Hugging Face model (or dataset) is kept of those uploaded under the same name by different owners.
    grouped = drop_huggingface_copies(dedupe_repositories(grouped))
    # By now curated_map also holds the seed lists and the new names of renamed curated repos, found by their old
    # names or by their curated ids. A curated repo is pinned in its entry's section by its id too, under a name the
    # run couldn't curate for it, as when another record had claimed the name (#44).
    curated_sections = {repo_id: curated_map[name] for repo_id, name in curated_names.items() if name in curated_map}
    final = finalize_categories(grouped, curated_map, pinned_papers, curated_sections)
    # Each pinned paper that isn't listed is reported, whatever ran (#61). After --skip-search, one saved as a Scholar
    # result is listed until the result expires, so a missing one is one that isn't saved as an arXiv paper.
    listed = {paper["html_url"] for paper in final["Research Papers & Articles"]}
    reason = ("it isn't saved as an arXiv paper, and --skip-search doesn't look it up" if skip_search
              else "arXiv didn't return it")
    for arxiv_id in pinned_papers:
        if arxiv_url(arxiv_id) not in listed:
            print(f"Pinned paper {arxiv_id} isn't listed: {reason}", file=sys.stderr)
    if not skip_search:
        describe_huggingface_entries(final)
    return final


def license_label(license_info: str | Mapping[str, Any] | None) -> str:
    """How an entry names a GitHub repo's license (#42): "license MIT", say, or license_name's "no license" or
    "custom license", which the README explains."""
    name = license_name(license_info)
    return name if name in (NO_LICENSE, CUSTOM_LICENSE) else f"license {name}"


def repo_to_markdown(repo: dict[str, Any]) -> str:
    name = clean_text(repo.get("full_name"))
    url = repo.get("html_url", "")
    # The entry quotes a description without emoji, and only the start of a long one. The saved data keeps all of it,
    # for the classifier (#42).
    desc = quoted_description(repo.get("description"))
    
    if repo.get("source") == "huggingface":
        likes = repo.get("stargazers_count") or 0
        downloads = repo.get("downloads") or 0
        pushed_at = repo.get("pushed_at")
        pushed_date = pushed_at[:10] if pushed_at else "N/A"
        # A model's task is labeled, not given as its description (#33).
        task = f" · task {clean_text(repo['pipeline_tag'])}" if repo.get("pipeline_tag") else ""
        return (
            f"- [{name}]({url}) — {desc} "
            f"🤗 · ❤️ {likes:,} · ⬇️ {downloads:,} · "
            f"updated {pushed_date}{task}"
        )

    if repo.get("type") == "paper":
        # The first author, year and first sentence. The saved data keeps every author and more of the text (#35).
        return f"- [{name}]({url}) — {paper_entry_text(repo) or 'No description provided.'}"

    language = repo.get("language") or "N/A"
    forks = repo.get("forks_count") or repo.get("forks") or 0
    stars = star_count(repo)
    pushed_at = repo.get("pushed_at")
    pushed_date = pushed_at[:10] if pushed_at else "N/A"

    return (
        f"- [{name}]({url}) — {desc} "
        f"`{language}` · ⭐ {stars:,} · forks {forks:,} · "
        f"updated {pushed_date} · {license_label(repo.get('license'))}"
    )


def readme_sections(grouped: Mapping[str, list[dict[str, Any]]]) -> dict[str, list[dict[str, Any]]]:
    """The sections the README lists, and the language page with them (#15): all but the internal triage categories,
    and none with no entries (#34), since a link in the contents shouldn't lead to an empty section."""
    return {cat: repos for cat, repos in grouped.items() if cat not in INTERNAL_CATEGORIES and repos}


def generate_readme(grouped: dict[str, list[dict[str, Any]]], engines: Sequence[Engine] = ()) -> str:
    now = dt.datetime.now(dt.UTC).strftime("%Y-%m-%d %H:%M UTC")
    public_grouped = readme_sections(grouped)

    # Each section goes under its pillar, and the pillars and their sections keep PILLARS's order. A pillar with no
    # section left is left out too. A section in no pillar would drop out of the README with its entries, so it's an
    # error instead. The run doesn't meet it: the tests hold the classifier's rules and the curated categories to
    # CATEGORIES, so every section the run gives is one of those, and each of those is in a pillar (#15).
    placed = {section for sections in PILLARS.values() for section in sections}
    unplaced = [category for category in public_grouped if category not in placed]
    if unplaced:
        raise ValueError(f"No pillar in PILLARS lists these sections: {', '.join(unplaced)}")
    pillars: dict[str, list[str]] = {}
    for pillar, sections in PILLARS.items():
        listed = [section for section in sections if section in public_grouped]
        if listed:
            pillars[pillar] = listed

    contents_lines: list[str] = []
    for pillar, sections in pillars.items():
        contents_lines.append(f"- [{pillar}](#{heading_anchor(pillar)})")
        contents_lines.extend(f"  - [{section}](#{heading_anchor(section)})" for section in sections)
    contents = "\n".join(contents_lines)
    badges = language_badges(public_grouped)

    lines: list[str] = [
        # Above the title, so it's the first thing anyone editing the file sees. GitHub doesn't show it (#40).
        "<!-- Generated every day by scripts/update_readme.py, so edits to this file are lost. "
        "To change the list, see CONTRIBUTING.md. -->",
        "",
        "# Awesome Quant",
        "",
        "A curated list of quantitative research, trading research, and market microstructure resources.",
        "",
        # Under the description, so the badges are the first links a reader meets (#15).
        *([badges, ""] if badges else []),
        "The list is automatically refreshed from GitHub repository metadata.",
        "",
        # So readers know before they reuse a repo's code (#42).
        "Each repo's entry names its license: *no license* means the repo has no license file, which "
        "[generally means](https://choosealicense.com/no-permission/) no permission to use, modify or share its code, "
        "and *custom license* means GitHub couldn't match its license to a standard one.",
        "",
        "## Contents",
        "",
        contents,
        "",
    ]

    for pillar, sections in pillars.items():
        lines.append(f"## {pillar}")
        lines.append("")
        for section in sections:
            lines.append(f"### {section}")
            lines.append("")
            if section == TABLE_SECTION:
                # The table can compare engines from any section, so it gets all the README's entries (#15).
                lines.extend(engine_table(engines, [repo for repos in public_grouped.values() for repo in repos]))
            for repo in public_grouped[section]:
                lines.append(repo_to_markdown(repo))
            lines.append("")

    lines.extend(
        [
            "## Contribution Guidelines",
            "",
            # Contributions go to the files the run reads, not to the ones it writes (#40).
            "Pull requests are welcome. This README is generated: a daily job rewrites it, so edits to it are lost. "
            "To add a repo, or move one to another section, add or change its entry in "
            "[data/curated_mappings.json](data/curated_mappings.json). [CONTRIBUTING.md](CONTRIBUTING.md) says what "
            "an entry needs, and which files not to edit.",
            "",
            "Good additions should be:",
            "",
            "- relevant to quantitative research, trading research, or market structure",
            "- useful for research, reproducibility, education, or infrastructure",
            "- documented well enough for others to evaluate",
            "- actively maintained or historically important",
            "",
            "Please avoid pure signal-selling projects, generic trading bots, or low-quality forks.",
            "",
            "## Disclaimer",
            "",
            "This repository is for research and education only. Nothing here is financial advice.",
            "",
            "## License",
            "",
            "This list, and everything else in the repository outside `scripts/`, is dedicated to the public domain "
            "under [CC0-1.0](LICENSE). The descriptions in the list and its data are quoted from the repos, papers, "
            "models and datasets they describe, and belong to their authors. The code in `scripts/` is under the "
            "[MIT License](scripts/LICENSE).",
            "",
            "---",
            "",
            f"Last auto-generated: {now}",
            "",
        ]
    )
    return "\n".join(lines)


def save_data(grouped: dict[str, list[dict[str, Any]]]) -> None:
    DATA_DIR.mkdir(exist_ok=True)
    compact: dict[str, list[dict[str, Any]]] = {}

    public_grouped = {cat: repos for cat, repos in grouped.items() if cat not in INTERNAL_CATEGORIES}
    candidates = grouped.get("Candidates to Review", [])

    for category, repos in public_grouped.items():
        compact[category] = []
        for repo in repos:
            license_info = repo.get("license")
            if isinstance(license_info, str):
                license_id = license_info
            else:
                license_id = (license_info or {}).get("spdx_id")
                
            forks = repo.get("forks_count") or repo.get("forks") or 0
            stars = star_count(repo)

            entry = {
                "id": repo.get("id") if github_id_key(repo) else None,
                "full_name": repo.get("full_name"),
                "type": repo.get("type", "github"),
                "source": repo.get("source"),
                "search_keyword": repo.get("search_keyword"),
                "html_url": repo.get("html_url"),
                "description": repo.get("description"),
                "language": repo.get("language"),
                "stars": stars,
                "stargazers_count": stars,
                "downloads": repo.get("downloads"),
                "forks": forks,
                "forks_count": forks,
                "pushed_at": repo.get("pushed_at"),
                "license": license_id,
                # The seed lists that link it, which count for the lists a run can't read (#42).
                "seed_sources": repo.get("seed_sources") or [],
            }
            if repo.get("source") == "scholar":
                entry["found_at"] = repo.get("found_at")  # for its expiry (#32)
            if repo.get("source") == "huggingface":
                entry["pipeline_tag"] = repo.get("pipeline_tag")  # a model's task, labeled in the README (#33)
            if is_github_record(repo):
                entry["topics"] = repo.get("topics") or []  # so a run that can't refresh them reads them (#51)
            compact[category].append(entry)

    DATA_PATH.write_text(
        json.dumps(compact, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    # Save candidates to internal artifacts
    compact_candidates = []
    for repo in candidates:
        stars = star_count(repo)
        forks = repo.get("forks_count") or repo.get("forks") or 0
        license_info = repo.get("license")
        if isinstance(license_info, str):
            license_id = license_info
        else:
            license_id = (license_info or {}).get("spdx_id")

        entry = {
            "id": repo.get("id") if github_id_key(repo) else None,
            "full_name": repo.get("full_name"),
            "type": repo.get("type", "github"),
            "html_url": repo.get("html_url"),
            "description": repo.get("description"),
            "topics": repo.get("topics") or [],
            "language": repo.get("language"),
            "stars": stars,
            "stargazers_count": stars,
            "forks": forks,
            "forks_count": forks,
            "pushed_at": repo.get("pushed_at"),
            "license": license_id,
            # Kept too, for a run that lists the candidate without reading the lists (#42).
            "seed_sources": repo.get("seed_sources") or [],
        }
        if repo.get("saved_under_taken_name"):
            # Kept only for the next run's lookup: its name and link were another repo's (#44).
            entry["saved_under_taken_name"] = True
        compact_candidates.append(entry)

    CANDIDATES_JSON_PATH.write_text(
        json.dumps(compact_candidates, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    cand_md_lines = [
        "# Internal Triage Log: Candidates to Review",
        "",
        "This artifact tracks newly discovered repositories that passed domain validation but require manual review or category mapping.",
        "",
        f"**Total candidates pending review:** {len(compact_candidates)}",
        "",
    ]
    # The repos kept out of a section as stale are listed last, each with the section it would be in (#42). Before
    # them, the records kept only so the next run looks them up again (#44).
    unsorted: list[str] = []
    kept: list[str] = []
    stale: list[str] = []
    for repo, c in zip(candidates, compact_candidates):
        line = (f"- [{c.get('full_name')}]({c.get('html_url')}) — {c.get('description')} "
                f"`{c.get('language') or 'N/A'}` · ⭐ {c.get('stars', 0):,} · "
                f"updated {(c.get('pushed_at') or 'N/A')[:10]}")
        if repo.get("stale_section"):
            stale.append(f"{line} · would be in {repo['stale_section']}")
        elif repo.get("saved_under_taken_name"):
            kept.append(line)
        else:
            unsorted.append(line)
    if not compact_candidates:
        cand_md_lines.append("_No candidates pending review._\n")
    if unsorted:
        cand_md_lines.extend(unsorted + [""])
    if kept:
        cand_md_lines.extend([
            "## Saved under another repo's name",
            "",
            "Each of these was saved under a name that this run or an earlier one curated for another repo, by that "
            "repo's id, or found another repo under, and couldn't be looked up since, so it isn't listed: its link may "
            "open another repo, or nothing. It's kept here so the next run looks it up again, and lists it under its "
            "new name if it has moved (#44).",
            "",
            *kept,
            "",
        ])
    if stale:
        years = STALE_AFTER_DAYS // 365
        cand_md_lines.extend([
            f"## Not pushed to in {years} years",
            "",
            f"Each of these would be listed in the section it names, but nobody has pushed to it in {years} years, "
            f"fewer than {STALE_SEED_LISTS} seed lists link it, and a repo that isn't stale took its place (#42). To "
            "list one anyway, curate it in data/curated_mappings.json.",
            "",
            *stale,
            "",
        ])

    CANDIDATES_MD_PATH.write_text("\n".join(cand_md_lines), encoding="utf-8")


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--check",
        action="store_true",
        help="Generate README content but do not write files.",
    )
    parser.add_argument(
        "--skip-search",
        action="store_true",
        help="Skip live search and rebuild categories and README from existing datasets and curated mappings. "
        "With GITHUB_TOKEN set, saved repos' metadata is still refreshed from the GitHub API.",
    )
    args = parser.parse_args()

    # First, so a file the table can't use stops the run before its searches (#47).
    engines = load_engines()
    grouped = collect_repositories(skip_search=args.skip_search)
    readme = generate_readme(grouped, engines)
    # Made before either file is written, so a run that fails here leaves no badges that lead to an old page.
    language_page = generate_language_page(readme_sections(grouped))

    if args.check:
        print(readme)
        return

    README_PATH.write_text(readme, encoding="utf-8")
    LANGUAGES_PATH.write_text(language_page, encoding="utf-8")
    save_data(grouped)

    print(f"Updated {README_PATH}")
    print(f"Updated {LANGUAGES_PATH}")
    print(f"Saved metadata to {DATA_PATH}")
    print(f"Saved internal candidates to {CANDIDATES_JSON_PATH} and {CANDIDATES_MD_PATH}")


if __name__ == "__main__":
    main()
