#!/usr/bin/env python3
"""
Auto-update README.md for awesome-quant.

Usage:
    python scripts/update_readme.py

Optional:
    GITHUB_TOKEN=ghp_xxx python scripts/update_readme.py

The script refreshes the metadata of previously listed repositories, searches
GitHub for new ones, filters candidates, groups them into quant-related
categories, and rewrites README.md.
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
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, NoReturn
from urllib.parse import quote, quote_plus, urlparse

# Auto-detect local .venv site-packages if available
_venv_lib = Path(__file__).resolve().parent.parent / ".venv" / "lib"
if _venv_lib.exists():
    for _p in _venv_lib.glob("python*/site-packages"):
        if _p.is_dir() and str(_p) not in sys.path:
            sys.path.insert(0, str(_p))

import requests

README_PATH = Path("README.md")
DATA_DIR = Path("data")
DATA_PATH = DATA_DIR / "github_repos.json"
CURATED_MAPPINGS_PATH = DATA_DIR / "curated_mappings.json"
CANDIDATES_JSON_PATH = DATA_DIR / "candidates_to_review.json"
CANDIDATES_MD_PATH = DATA_DIR / "candidates_to_review.md"
SEED_SOURCES_PATH = Path("data/seed_sources.txt")
# Papers that Research Papers & Articles never cuts, by arXiv id (#58).
PINNED_PAPERS_PATH = DATA_DIR / "pinned_papers.txt"
# Google Scholar search keywords: each run searches four of them, picked by the date.
SCHOLAR_KEYWORDS_PATH = DATA_DIR / "scholar_keywords.txt"
CONFIG_PATH = Path("api_keys.json")

INTERNAL_CATEGORIES = {
    "Candidates to Review",
}

def load_config() -> dict[str, str]:
    if CONFIG_PATH.exists():
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except json.JSONDecodeError as exc:
            print(f"Warning: Failed to parse {CONFIG_PATH}: {exc}", file=sys.stderr)
    return {}

CONFIG = load_config()

def get_api_key(service: str) -> str | None:
    token = os.getenv(service)
    if token:
        return token
    return CONFIG.get(service)

GITHUB_API = "https://api.github.com"
GITHUB_GRAPHQL_URL = f"{GITHUB_API}/graphql"
# Repositories looked up per GraphQL query, by the metadata refresh and the seed pass.
GRAPHQL_BATCH_SIZE = 50

GITHUB_FULL_NAME_RE = re.compile(r"^[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+$")
# A repo has at most 20 topics, so the first 20 are all of them (#51).
GRAPHQL_REPO_FRAGMENT = """
fragment RepoFields on Repository {
  databaseId
  nameWithOwner
  url
  description
  stargazerCount
  forkCount
  pushedAt
  isArchived
  isFork
  primaryLanguage { name }
  licenseInfo { spdxId }
  repositoryTopics(first: 20) { nodes { topic { name } } }
}
"""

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
    ],
    "Execution and HFT": [
        '"high frequency trading" framework stars:>50 fork:false archived:false',
        'trade execution algorithm stars:>20 fork:false archived:false',
        '"optimal execution" stars:>20 fork:false archived:false',
    ],
    # Exact phrases: with "finance" or "quantitative" added, these searches found nothing (#67)
    "Transaction Cost Analysis (TCA) & Market Impact": [
        '"transaction cost analysis" stars:>10 fork:false archived:false',
        '"market impact" stars:>10 fork:false archived:false',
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
    "Interview / Learning": [],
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
# places on top of them, for lists that are curated or found by search (#51).
LONGER_CATEGORIES = {"Research Papers & Articles": 50, "Source Lists": 40}
QUERY_RESULT_LIMIT = 15
MIN_STARS = 20
MAX_DAYS_SINCE_PUSH = 3650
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


# Rate limits, as GitHub asks clients to handle them:
# https://docs.github.com/en/rest/using-the-rest-api/best-practices-for-using-the-rest-api#handle-rate-limit-errors-appropriately
REST_ATTEMPTS = 4  # the first request, then up to three retries after a rate limit
MAX_RATE_LIMIT_WAIT = 3600.0  # seconds; a primary rate-limit window lasts an hour


def rate_limit_wait(response: requests.Response, attempt: int) -> float | None:
    """Seconds to wait before retrying a rate-limited response, or None if it isn't a rate limit.

    GitHub answers primary and secondary rate limits with 403 or 429. Use retry-after when it is sent;
    when no requests remain, wait for the reset time; otherwise wait a minute, doubling on each retry.
    Every response carries a reset time, so it alone doesn't mean a rate limit: a 403 for another
    reason, such as a blocked repo, would fail again however long the wait.
    """
    if response.status_code not in (403, 429):
        return None
    retry_after = response.headers.get("retry-after", "")
    if retry_after.isdigit():
        return float(retry_after)
    backoff = 60.0 * 2 ** attempt
    if response.headers.get("x-ratelimit-remaining") == "0":
        reset = response.headers.get("x-ratelimit-reset", "")
        return max(int(reset) - time.time(), 0.0) if reset.isdigit() else backoff
    if response.status_code == 429 or "secondary rate limit" in response.text.lower():
        return backoff
    return None


class GitHubAPIError(RuntimeError):
    """An error response from the GitHub REST API; `status` is its HTTP status code."""

    def __init__(self, status: int, message: str):
        super().__init__(message)
        self.status = status


def request_json(url: str, headers: dict[str, str]) -> dict[str, Any]:
    """GET a GitHub REST API URL and return its JSON.

    Waits and retries while rate-limited, making at most REST_ATTEMPTS requests. Raises GitHubAPIError
    for any other error response, or when the rate limit lasts longer than that. Network errors and
    bodies that aren't JSON raise requests exceptions instead.
    """
    for attempt in range(REST_ATTEMPTS):
        response = requests.get(url, headers=headers, timeout=30)
        if response.status_code < 400:
            return response.json()
        wait = rate_limit_wait(response, attempt)
        if wait is None or attempt == REST_ATTEMPTS - 1:
            break
        wait = min(wait, MAX_RATE_LIMIT_WAIT)
        print(
            f"GitHub rate limit ({response.status_code}) on {url}; "
            f"retry {attempt + 1} of {REST_ATTEMPTS - 1} in {wait:.0f}s",
            file=sys.stderr,
        )
        time.sleep(wait + 1.0)
    raise GitHubAPIError(response.status_code, f"GitHub API error {response.status_code}: {response.text[:300]}")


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


def fetch_repo_metadata(owner: str, repo: str, headers: dict[str, str]) -> dict[str, Any] | None:
    url = f"{GITHUB_API}/repos/{owner}/{repo}"
    try:
        return request_json(url, headers)
    except Exception as exc:
        print(f"Failed metadata: {owner}/{repo} — {exc}", file=sys.stderr)
        return None


def is_github_record(repo: dict[str, Any]) -> bool:
    """True for GitHub repository records (saved candidates have no "type" field)."""
    return repo.get("type", "github") == "github" and "github.com/" in (repo.get("html_url") or "")


def github_id_key(repo: dict[str, Any]) -> str | None:
    """Key for GitHub's numeric repository id, which survives renames and transfers."""
    repo_id = repo.get("id")
    if isinstance(repo_id, int) and not isinstance(repo_id, bool) and is_github_record(repo):
        return f"github-id:{repo_id}"
    return None


def graphql_repo_to_record(node: dict[str, Any]) -> dict[str, Any]:
    """Convert a GraphQL Repository node into the REST-style fields used by this script."""
    stars = node.get("stargazerCount") or 0
    forks = node.get("forkCount") or 0
    return {
        "id": node.get("databaseId"),
        "full_name": node.get("nameWithOwner"),
        "html_url": node.get("url"),
        "description": node.get("description"),
        "language": (node.get("primaryLanguage") or {}).get("name"),
        "license": (node.get("licenseInfo") or {}).get("spdxId"),
        # Set both spellings so a stale value can never shadow a fresh 0.
        "stargazers_count": stars,
        "stars": stars,
        "forks_count": forks,
        "forks": forks,
        "pushed_at": node.get("pushedAt"),
        "archived": bool(node.get("isArchived")),
        "fork": bool(node.get("isFork")),
        "topics": [
            topic["topic"]["name"]
            for topic in (node.get("repositoryTopics") or {}).get("nodes") or []
            if topic and topic.get("topic")
        ],
    }


def rest_repo_to_record(data: dict[str, Any]) -> dict[str, Any]:
    """Convert a REST repository object into the fields graphql_repo_to_record() gives."""
    stars = data.get("stargazers_count") or 0
    forks = data.get("forks_count") or 0
    return {
        "id": data.get("id"),
        "full_name": data.get("full_name"),
        "html_url": data.get("html_url"),
        "description": data.get("description"),
        "language": data.get("language"),
        "license": (data.get("license") or {}).get("spdx_id"),
        "stargazers_count": stars,
        "stars": stars,
        "forks_count": forks,
        "forks": forks,
        "pushed_at": data.get("pushed_at"),
        "archived": bool(data.get("archived")),
        "fork": bool(data.get("fork")),
        "topics": list(data.get("topics") or []),
    }


def post_graphql(query: str, headers: dict[str, str], attempts: int = 3) -> dict[str, Any]:
    """POST a GraphQL query, retrying briefly on server errors and on rate limits that say when to retry."""
    response = None
    for attempt in range(attempts):
        response = requests.post(GITHUB_GRAPHQL_URL, json={"query": query}, headers=headers, timeout=60)
        if response.status_code == 200:
            return response.json()
        retry_after = response.headers.get("retry-after", "")
        if response.status_code in (403, 429) and retry_after.isdigit():
            time.sleep(min(int(retry_after), 120) + 1.0)
            continue
        if response.status_code in (500, 502, 503, 504):
            time.sleep(5.0 * (attempt + 1))
            continue
        break
    raise RuntimeError(f"GitHub GraphQL error {response.status_code}: {response.text[:300]}")


def fetch_repos_graphql(full_names: list[str], headers: dict[str, str]) -> dict[str, dict[str, Any] | None]:
    """Fetch current metadata for many repositories with batched GraphQL queries.

    Returns {name.lower(): record} for repositories GitHub found (lookups follow renames and
    transfers) and {name.lower(): None} for those it reports as NOT_FOUND. Names whose lookup
    failed for any other reason are left out: the refresh keeps their saved data, and the seed
    pass skips them until the next run.
    """
    results: dict[str, dict[str, Any] | None] = {}
    names = sorted({name.strip().lower() for name in full_names if GITHUB_FULL_NAME_RE.match(name.strip())})
    for start in range(0, len(names), GRAPHQL_BATCH_SIZE):
        batch = names[start:start + GRAPHQL_BATCH_SIZE]
        fields = []
        for index, name in enumerate(batch):
            owner, repo = name.split("/", 1)
            fields.append(
                f"r{index}: repository(owner: {json.dumps(owner)}, name: {json.dumps(repo)}) {{ ...RepoFields }}"
            )
        query = "query {\n" + "\n".join(fields) + "\n}\n" + GRAPHQL_REPO_FRAGMENT
        try:
            payload = post_graphql(query, headers)
        except Exception as exc:
            print(f"GitHub lookup failed for a batch of {len(batch)} repos: {exc}", file=sys.stderr)
            continue
        data = payload.get("data") or {}
        not_found = {
            error["path"][0]
            for error in payload.get("errors") or []
            if error.get("type") == "NOT_FOUND" and error.get("path")
        }
        for index, name in enumerate(batch):
            alias = f"r{index}"
            node = data.get(alias)
            if node:
                results[name] = graphql_repo_to_record(node)
            elif alias in not_found:
                results[name] = None
    return results


def fetch_repo_by_id(repo_id: int, headers: dict[str, str]) -> dict[str, Any] | None:
    """Look a GitHub repository up by its id, which stays the same through renames and transfers.

    Returns it under its current name, with the fields graphql_repo_to_record() gives, or None when
    GitHub has no repository with that id (it was deleted, or the token can't see it). Raises for any
    other failure.
    """
    try:
        data = request_json(f"{GITHUB_API}/repositories/{repo_id}", headers)
    except GitHubAPIError as exc:
        if exc.status == 404:
            return None
        raise
    return rest_repo_to_record(data)


def follow_saved_ids(
    saved_ids: Mapping[str, int], fresh: dict[str, dict[str, Any] | None], headers: dict[str, str],
    curated_ids: Mapping[str, int] | None = None,
) -> None:
    """Answer a reused name with the repo saved or curated under it, looked up by id, not the repo now under it (#44).

    `saved_ids` maps lower-case names to the repo id saved for them, and `curated_ids` to the one curated for
    them. A curated id wins over a saved one for the same name: it says which repo the curated name means. GitHub
    redirects a renamed or transferred repo's old name to it until a repo is created under that name; from
    then on, a lookup by name finds the new repo, which has another id. So when the id found under a name
    isn't the id given for it, the repo with that id is looked up, and that answer replaces the one in
    `fresh` for the name: the repo under its current name, or None (not found) if GitHub has no repo with
    that id any more, as for a repo deleted and then created again under its name. If the lookup by id
    fails, the name's answer is removed, so a record keeps its saved data, as for any failed lookup.
    Records saved without an id can't be checked; the refresh gives them one.

    A curated name answered this way by a repo gets a warning, on every run until its entry is updated: the
    curated repo may have been renamed after another repo took its name, or the curated id may be mistyped,
    and only a person can tell which. A saved name needs none, since its record moves to the new name.
    """
    curated_ids = curated_ids or {}
    for name, repo_id in {**saved_ids, **curated_ids}.items():
        found = fresh.get(name)
        if not found or found.get("id") == repo_id:
            continue
        kind = "curated" if name in curated_ids else "saved"
        print(f"  reused name: {name} is now repo id {found.get('id')}, not the {kind} id {repo_id}; "
              f"looking the {kind} repo up by id", file=sys.stderr)
        try:
            fresh[name] = fetch_repo_by_id(repo_id, headers)
        except Exception as exc:
            print(f"  lookup by id failed for {name} (id {repo_id}): {exc}", file=sys.stderr)
            del fresh[name]
            continue
        followed = fresh[name]
        if kind == "curated" and followed:
            print(f"::warning::Curated name {name} now belongs to repo id {found.get('id')}, not its curated id "
                  f"{repo_id}, so the entry follows repo {repo_id}, now named {followed.get('full_name')}. If that's "
                  "the curated repo, update the entry's name in data/curated_mappings.json; if not, correct its id "
                  "there.", file=sys.stderr)


def refresh_github_records(
    records: list[dict[str, Any]], headers: dict[str, str], extra_names: Iterable[str] = (),
    curated_ids: Mapping[str, int] | None = None,
) -> tuple[list[dict[str, Any]], dict[str, str]]:
    """Re-fetch saved GitHub records so stars, forks, renames and deletions stay current.

    Records GitHub reports as not found are dropped; records whose lookup failed keep their
    saved data, and a saved description is kept when GitHub has none. A record whose name GitHub
    now gives to another repo is looked up by its saved id instead (see follow_saved_ids).
    Raises RuntimeError, so the run fails and nothing is committed, when the answers point to a
    token or API problem: every lookup failed, or more repos came back not found than real
    deletions explain (GitHub also answers NOT_FOUND for repos the token can't see, and dropping
    those would empty the list). `extra_names` (the curated keys) are looked up too, so a repo
    curated under an old name is matched on every run, not only on the run that first sees the
    rename. `curated_ids` maps some of them to the id curated for them, which is checked as a saved
    id is, on every run. It wins over a record's id for the same name: it says which repo the curated
    name means. When the run follows one to a repo under another name, it warns. Returns the records
    to keep and a {old_name: new_name} map (lower-case) of every looked-up repository that was renamed
    or transferred.
    """
    record_names = {(r.get("full_name") or "").strip().lower() for r in records if is_github_record(r)}
    all_names = record_names | {name.strip().lower() for name in extra_names}
    names = sorted(name for name in all_names if GITHUB_FULL_NAME_RE.match(name))
    if not names:
        return records, {}
    if "Authorization" not in headers:
        print("Skipping metadata refresh because GITHUB_TOKEN is not set (GitHub GraphQL requires a token).", file=sys.stderr)
        return records, {}

    print(f"Refreshing metadata for {len(names)} GitHub repos (saved entries and curated names)...", file=sys.stderr)
    fresh = fetch_repos_graphql(names, headers)
    saved_ids = {(r.get("full_name") or "").strip().lower(): r["id"] for r in records if github_id_key(r)}
    follow_saved_ids(saved_ids, fresh, headers, curated_ids)
    missing = sorted(name for name, meta in fresh.items() if meta is None)
    # GitHub answers NOT_FOUND for repos the token can't see, too, and only a few listed repos are deleted
    # on any one day, so NOT_FOUND for more than a tenth of the answered lookups means a token or API problem.
    # The limit counts answered lookups, not every name, so it still holds when most batches failed.
    not_found_limit = max(10, len(fresh) // 10)
    problem = ""
    if not fresh:
        problem = f"GitHub metadata refresh failed for all {len(names)} repos"
    elif len(missing) > not_found_limit:
        problem = f"GitHub reported {len(missing)} of {len(fresh)} answered lookups as not found (more than {not_found_limit})"
    if problem:
        # Name some of them, so a token problem (every repo) can be told apart from real deletions.
        for name in missing[:20]:
            print(f"  not found: {name}", file=sys.stderr)
        if len(missing) > 20:
            print(f"  ... and {len(missing) - 20} more", file=sys.stderr)
        message = f"{problem}; check GITHUB_TOKEN and the GraphQL API. The saved data was left unchanged."
        print(f"::error::{message}", file=sys.stderr)  # GitHub Actions annotation
        raise RuntimeError(message)
    renamed = {
        name: meta["full_name"].lower()
        for name, meta in fresh.items()
        if meta and meta.get("full_name") and meta["full_name"].lower() != name
    }

    kept: list[dict[str, Any]] = []
    for repo in records:
        name = (repo.get("full_name") or "").strip().lower()
        if not is_github_record(repo) or name not in fresh:
            kept.append(repo)  # not a GitHub repo, or the lookup failed: keep the saved data
            continue
        meta = fresh[name]
        if meta is None:
            continue  # deleted, made private, or renamed without a redirect
        saved_description = repo.get("description")
        repo.update(meta)
        if not repo.get("description") and saved_description:
            repo["description"] = saved_description  # GitHub has none; keep the saved (maybe hand-written) one
        repo["type"] = "github"
        repo.pop("_cached", None)
        kept.append(repo)

    failed = len(names) - len(fresh)
    print(
        f"Refreshed {len(fresh) - len(missing)} repos: {len(renamed)} renamed, "
        f"{len(missing)} not found, {failed} lookups failed (saved data kept).",
        file=sys.stderr,
    )
    if failed:
        # GitHub Actions annotation, so partial failures show on the run's summary page.
        print(f"::warning::Metadata refresh failed for {failed} of {len(names)} repos; their saved data was kept.",
              file=sys.stderr)
    for old_name, new_name in sorted(renamed.items()):
        print(f"  renamed: {old_name} -> {new_name}", file=sys.stderr)
    for name in missing:
        print(f"  not found: {name}", file=sys.stderr)
    return kept, renamed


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
        "description": f"Authors: {', '.join(authors)}. {desc}",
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
            "description": " ".join(f"{pub_info}. {result.get('snippet', '')}".split()),
            "pushed_at": None,
            "found_at": found_at,
            "seed_discovered": True,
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
            return [huggingface_record(item.get("id"), item, is_dataset) for item in response.json()]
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


def extract_links(markdown_text: str) -> set[tuple[str, str, str]]:
    """Returns a set of (type, url, id) tuples."""
    links = set()
    for match in GITHUB_REPO_RE.finditer(markdown_text):
        normalized = normalize_github_repo_url(match.group(0))
        if normalized:
            owner, repo = match.group(1), match.group(2)
            repo = repo.removesuffix(".git")
            links.add(("github", normalized, f"{owner}/{repo}"))
            
    for match in ARXIV_RE.finditer(markdown_text):
        links.add(("arxiv", match.group(0), match.group(1)))

    for match in HUGGINGFACE_DATASET_RE.finditer(markdown_text):
        hf_id = match.group(1)
        links.add(("huggingface_dataset", match.group(0), hf_id))

    for match in HUGGINGFACE_RE.finditer(markdown_text):
        hf_id = match.group(1)
        prefix = hf_id.split("/")[0]
        if prefix in ("datasets", "spaces", "docs", "blog", "tasks", "pricing", "models"):
            continue
        links.add(("huggingface", match.group(0), hf_id))
        
    return links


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


def clean_text(value: str | None) -> str:
    if not value:
        return ""
    value = html.unescape(value)
    value = value.replace("\n", " ").replace("|", "\\|")
    value = " ".join(value.split())
    return value.strip()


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
}

QUANT_KEYWORDS = {
    "quant", "quantitative", "trading", "trader", "trade", "trades", "market",
    "markets", "stock", "stocks", "equity", "equities", "crypto", "cryptocurrency",
    "bitcoin", "btc", "eth", "ethereum", "futures", "options", "option", "forex",
    "fx", "fixed income", "bond", "bonds", "yield curve", "credit risk", "derivatives",
    "hedge fund", "alpha", "alphas", "factor", "factors", "backtest", "backtesting",
    "order book", "orderbook", "limit order", "lob", "hft", "high frequency",
    "high-frequency", "microstructure", "slippage", "broker", "brokerage",
    "exchange", "arbitrage", "stat arb", "statistical arbitrage", "pairs trading",
    "market making", "market maker", "liquidity", "tca", "transaction cost",
    "portfolio", "asset allocation", "risk management", "value at risk", "var",
    "volatility", "implied volatility", "black-scholes", "black scholes", "heston",
    "fintech", "algorithmic trading", "algo trading", "execution engine", "ctp",
    "qmt", "tushare", "akshare", "sec edgar", "10-k", "financial data", "market data",
    "tick data", "financial engineering", "securities", "investing", "investment",
    "finance", "financial", "cointegration", "sharpe", "drawdown", "pnl", "orderflow",
    "order flow", "smart beta", "mean variance", "risk parity", "amm", "mev", "defi",
    "candlestick", "tearsheet", "econometric", "econometrics", "causal inference",
    "fix engine", "fix protocol", "asset management", "wealth management",
    "time series database", "tick database", "kdb", "questdb", "timescaledb",
    "order routing", "matching engine", "technical analysis", "technical indicator",
    "technical indicators", "time series analysis", "time-series analysis",
    "time series forecasting", "timesfm", "chronos", "alphalens", "pyfolio",
    "quantstats", "zipline", "backtrader", "finrl", "fingpt", "qlib", "vnpy",
    "nautilus", "hftbacktest"
}

CHINESE_QUANT_KEYWORDS = [
    "金融", "量化", "交易", "股票", "期货", "期权", "研报", "策略", "行情",
    "投资", "基金", "资管", "证券", "回测", "金工", "买方", "卖方", "标的",
    "仓位", "分时", "k线", "均线", "因子", "套利", "高频", "做市"
]

QUANT_REGEX = re.compile(
    r"\b(" + "|".join(re.escape(k) for k in sorted(QUANT_KEYWORDS, key=len, reverse=True)) + r")\b",
    re.IGNORECASE,
)


def keyword_text(value: str) -> str:
    """Lowercase text with hyphens and underscores read as spaces, so "time-series" and
    "reinforcement_learning" match the keywords "time series" and "reinforcement learning" (#26)."""
    return clean_text(re.sub(r"[-_]", " ", value)).lower()


def repo_keyword_text(repo: dict[str, Any]) -> str:
    """What the negative keywords read: the repo's name without its owner, then its description (#26).

    An owner's name says nothing about the repo: grahammccain isn't about AMMs. The name and description run
    together, so a negative keyword can start in one and end in the other: "best-forex", "Signals for EURUSD"
    is a forex signal. section_scores() reads the name as a clause of its own (#51).
    """
    name = (repo.get("full_name") or "").rsplit("/", 1)[-1]
    return keyword_text(f"{name} {repo.get('description') or ''}")


@functools.cache
def keyword_regex(keywords: tuple[str, ...]) -> re.Pattern[str]:
    """Compile keywords into one regex that matches any of them as whole words (#26).

    A keyword also matches its plural with s. A trailing * matches the rest of a word, so "optimi*"
    matches optimize and optimisation. Chinese doesn't put spaces between words, so keywords in Chinese
    match anywhere in the text, and English keywords match next to Chinese characters: "llm" matches
    基于LLM的量化交易.
    """
    patterns = []
    for keyword in keywords:
        keyword = keyword_text(keyword)
        if not keyword.isascii():
            patterns.append(re.escape(keyword))
        elif keyword.endswith("*"):
            patterns.append(r"\b" + re.escape(keyword[:-1]) + r"\w*")
        else:
            patterns.append(r"\b" + re.escape(keyword) + r"s?\b")
    # ASCII mode: only ASCII letters and digits make words, so Chinese characters and accented letters break them
    return re.compile("|".join(patterns), re.ASCII)


def mentions(text: str, *keywords: str) -> bool:
    """True if text from keyword_text() contains any of the keywords, as keyword_regex() matches them."""
    return keyword_regex(keywords).search(text) is not None


ASSET_CLASSES = (
    ("stock", "equity", "equities"),
    ("forex", "fx", "foreign exchange"),
    ("crypto*", "bitcoin"),
    ("commodit*",),
    ("futures",),
    ("bond", "fixed income"),
    ("etf",),
)


ASSET_CLASS_KEYWORDS = tuple(keyword for names in ASSET_CLASSES for keyword in names)


def lists_asset_classes(text: str) -> bool:
    """True if text from keyword_text() names three or more asset classes, as a multi-asset data API does."""
    return sum(mentions(text, *names) for names in ASSET_CLASSES) >= 3


# Finance keywords too broad to make a topic count on their own (#70). General tools list "finance" among the
# fields they serve, as Plotly's Dash does, research tools list "econometrics" and "causal-inference", and Redis's
# "message-broker" isn't a broker. Others, like "futures" or "portfolio", have other meanings in software too, but
# among the repos found on 2026-12-09, no topic let noise in through one of them. Add a keyword here when one does.
TOPIC_KEYWORDS_TOO_BROAD = frozenset({"finance", "broker", "econometrics", "causal inference"})


def has_finance_topic(repo: dict[str, Any]) -> bool:
    """True if one of the repo's topics has a finance keyword that isn't too broad, anywhere in the topic. Topics
    are read as keyword_text() reads them, so "fixed-income" and "finance-market-trading" count, and
    "message-broker" doesn't (#70)."""
    return any(
        match.group(0) not in TOPIC_KEYWORDS_TOO_BROAD
        for topic in repo.get("topics") or []
        for match in QUANT_REGEX.finditer(keyword_text(topic))
    )


def is_domain_relevant(repo: dict[str, Any], curated: dict[str, str] | None = None) -> bool:
    """Validates that a repository belongs to quantitative finance, trading, or market analysis."""
    if repo.get("type") == "paper" or repo.get("source") in ("arxiv", "scholar"):
        return True
    if repo.get("source") == "huggingface" or repo.get("type") in ("huggingface", "huggingface_dataset"):
        return True

    name = clean_text(repo.get("full_name")).lower()
    if curated and name in curated:
        return True

    # Topics can say what the name and description don't: QuantLib's description is "The QuantLib C++ library",
    # and its one topic is "quantitative-finance" (#70). This comes before the awesome-list check, so a finance
    # topic lets an awesome list in too.
    if has_finance_topic(repo):
        return True

    desc = clean_text(repo.get("description")).lower()
    text = f"{name} {desc}"

    # Generic awesome list filter: if it starts with awesome- or is an awesome list,
    # it must specifically mention finance / quant / trading terms
    if "awesome-" in name or "awesome list" in text or "curated list" in text:
        quant_list_signals = ["quant", "trading", "finance", "financial", "market", "fintech", "systematic", "stock"]
        if not any(signal in text for signal in quant_list_signals):
            return False

    # Words joined by "_" count, as they do for the section rules, so "imperial_hft" is about HFT (#73). The
    # curated lookup above keeps the real name: curated names can contain "_", like nautechsystems/nautilus_trader.
    if QUANT_REGEX.search(text.replace("_", " ")):
        return True
    for ckw in CHINESE_QUANT_KEYWORDS:
        if ckw in text:
            return True

    return False


def has_taken_curated_name(repo: dict[str, Any], curated_ids: Mapping[str, int] | None) -> bool:
    """True for a GitHub repo under a curated name whose id isn't the one curated for it: another repo took the name.

    GitHub lets a new repo take a renamed repo's old name, so the name alone doesn't say it's the curated repo (#44).
    """
    curated_id = (curated_ids or {}).get((repo.get("full_name") or "").strip().lower())
    return curated_id is not None and github_id_key(repo) is not None and repo["id"] != curated_id


def is_bad_repo(
    repo: dict[str, Any], curated: dict[str, str] | None = None, curated_ids: Mapping[str, int] | None = None
) -> bool:
    full_name = (repo.get("full_name") or "").strip().lower()

    # Tier 1: Explicit blacklist, mostly of general-purpose programming / ML libraries
    if full_name in BLACKLISTED_REPOS:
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
        return likes < HF_MIN_LIKES and (repo.get("downloads") or 0) < HF_MIN_DOWNLOADS

    if mentions(repo_keyword_text(repo), *NEGATIVE_KEYWORDS):
        return True

    desc = clean_text(repo.get("description"))
    if len(desc) > 1000:
        return True
    if repo.get("archived") or repo.get("fork"):
        return True
    stars = repo.get("stargazers_count") or repo.get("stars") or 0
    if stars < MIN_STARS:
        return True
    if repo.get("pushed_at") and days_since(repo.get("pushed_at")) > MAX_DAYS_SINCE_PUSH:
        return True

    # Tier 2: Domain relevance validation check
    if not is_domain_relevant(repo, curated):
        return True

    return False


@dataclass(frozen=True)
class SectionRule:
    """The keywords that file a repo under a section (#51).

    A text names the section when it mentions one of `keywords`, or a word from each half of one of `pairs`.
    `name_keywords` count in the repo's name and topics only. `fallback_keywords` are generic words, which
    count only when no section's other keywords match.
    """

    section: str
    keywords: tuple[str, ...] = ()
    pairs: tuple[tuple[tuple[str, ...], tuple[str, ...]], ...] = ()
    name_keywords: tuple[str, ...] = ()
    fallback_keywords: tuple[str, ...] = ()

    def matches(self, text: str) -> bool:
        """True if text from keyword_text() mentions one of the keywords, or a word from each half of a pair."""
        return (bool(self.keywords) and mentions(text, *self.keywords)) or any(
            mentions(text, *first) and mentions(text, *second) for first, second in self.pairs
        )

    def matches_name(self, name: str) -> bool:
        return bool(self.name_keywords) and mentions(name, *self.name_keywords)


# A repo is filed under the section it scores highest for (#51). A tie goes to the section that comes first,
# so specific sections come before general ones (#26).
SECTION_RULES = (
    SectionRule("Research Frameworks", pairs=((("framework",), ("research", "quant*")),)),
    SectionRule("Backtesting", ("backtest*",)),
    SectionRule("Simulation & Synthetic Data", ("synthetic data",),
                pairs=((("simulation",), ("market", "trading", "exchange", "synthetic")),)),
    SectionRule("Performance Analytics & Attribution",
                ("performance attribution", "portfolio analytics", "portfolio performance", "performance analytics",
                 "tearsheet", "quantstats", "pyfolio")),
    SectionRule("Factor Investing & Smart Beta",
                ("smart beta", "factor investing", "factor model", "factor portfolio")),
    SectionRule("Alpha Research", ("factor", "alpha")),
    SectionRule("Statistical Arbitrage", ("statistical arbitrage", "pairs trading", "pair trading", "stat arb"),
                pairs=((("arbitrage",), ("trading", "crypto*")),)),
    SectionRule("Event-Driven Trading", ("corporate action",), pairs=((("event driven", "earnings"), ("trading",)),)),
    SectionRule("Market Making & Liquidity Provision",
                ("market making", "market maker", "liquidity provision", "avellaneda stoikov")),
    # Before time series analysis, which ties with it on every time-series database
    SectionRule("Time-Series Databases & Data Infrastructure",
                ("timeseries database", "tick database", "kdb", "questdb"),
                pairs=((("database", "datastore"), ("time series", "tick data", "orderbook", "order book")),)),
    SectionRule("Time Series Analysis & Econometrics",
                ("econometric*", "time series", "cointegration", "causal inference", "计量经济"),
                pairs=((("forecasting",), ("statistical", "probabilistic", "hierarchical")),)),
    SectionRule("Fixed Income & Credit Models",
                ("fixed income", "bond pricing", "yield curve", "interest rate", "credit risk")),
    SectionRule("Foreign Exchange (FX) & Commodities", ("foreign exchange", "fx trading", "commodit*")),
    SectionRule("Portfolio Optimization", pairs=((("portfolio",), ("optimi*", "allocation", "parity")),)),
    # Candlestick charts, but not candlestick patterns, which are technical analysis (see Utilities)
    SectionRule("Financial Visualization & Dashboards", ("trading dashboard", "mplfinance"),
                pairs=((("candlestick",), ("chart*", "plot*")), (("visualization",), ("financial",)),
                       (("plotter",), ("option",)))),
    # Before execution and HFT, which ties with it on an FPGA trading system
    SectionRule("Hardware Acceleration (FPGA & GPU)", ("fpga",), pairs=((("gpu",), ("accelerat*", "cuda")),)),
    # Before risk modeling, which ties with it on a library for pricing derivatives and managing their risk
    SectionRule("Derivatives & Options Pricing",
                pairs=((("option", "derivative"), ("pricing", "greeks", "volatility", "black scholes", "heston")),)),
    SectionRule("Risk Modeling", pairs=((("risk",), ("model*", "manag*", "value at risk")),)),
    SectionRule("Market Microstructure", ("microstructure", "order book", "imbalance")),
    SectionRule("Transaction Cost Analysis (TCA) & Market Impact",
                ("transaction cost analysis", "market impact", "slippage model*", "tca")),
    SectionRule("Brokerage & Exchange APIs (Execution Frameworks)", ("interactive brokers", "ibkr", "alpaca", "ccxt"),
                pairs=((("broker*",), ("api",)),)),
    SectionRule("Execution and HFT", ("hft", "high frequency", "execution")),
    SectionRule("Reinforcement Learning for Trading", ("reinforcement learning", "q learning", "强化学习", "finrl"),
                pairs=((("drl",), ("trading",)),)),
    SectionRule("LLM / AI Agents for Finance",
                ("llm", "gpt", "large language", "ai agent", "agentic", "multi agent", "financial agent",
                 "trading agent")),
    SectionRule("Financial NLP (Traditional)",
                pairs=((("nlp", "sentiment"), ("finance", "financial", "sec", "edgar", "10-k")),)),
    SectionRule("Machine Learning for Trading", ("deep learning", "machine learning", "neural network")),
    SectionRule("DeFi & MEV", ("mev", "maximal extractable value", "amm", "impermanent loss")),
    SectionRule("Crypto Quant", ("crypto*", "bitcoin", "defi", "binance", "kucoin", "huobi")),
    SectionRule("Alternative Data & Web Scraping", ("alternative data",),
                pairs=((("scraper",), ("finance", "financial", "trading")),)),
    SectionRule("Data and Feeds", ("financial data", "stock data", "tradingview", "金融資料", "行情"),
                pairs=((("data", "dataset"), ("api", "feed", "market")),)),
    SectionRule("Quantum Finance", ("quantum finance",), pairs=((("quantum computing",), ("finance", "trading")),)),
    # Notebooks too: many go with a book or a course
    SectionRule("Academic Resources", ("course", "book", "cookbook", "handbook", "notebook", "academic"),
                fallback_keywords=("paper",)),
    SectionRule("Interview / Learning", ("interview", "tutorial"), fallback_keywords=("learn",)),
    SectionRule("Source Lists", ("curated list", "awesome list"), name_keywords=("awesome",)),
    SectionRule("Utilities", ("indicator", "technical analysis"),
                fallback_keywords=("library", "util", "utility", "utilities")),
)

# Names and phrases read as what they mean (#51), when they hold another section's keyword or hide their own:
# scikit-learn isn't a lesson, Alpha Vantage sells market data, paper trading isn't a paper, an automated market
# maker is DeFi's, non-options strategies aren't options, and NetFPGA is an FPGA platform (#69).
READ_AS = {
    "scikit learn": "machine learning",
    "alpha vantage": "market data",
    "paper trading": "simulated trading",
    "automated market maker": "amm",
    "non option": "other",
    "netfpga": "fpga",
}

# Points toward a section (#51): its keywords in the repo's name and description, outside a list or only in
# one, and one or more of the repo's topics that name it.
TEXT_POINTS = 2
LIST_POINTS = 1
TOPIC_POINTS = 1
# Topics file a repo by themselves only when two of them name the same section: one alone often names a side
# of the repo, or holds a keyword by chance.
TOPICS_TO_FILE = 2

# What ends a clause, and what separates the items of a list, in English and Chinese
CLAUSE_END_RE = re.compile(r"[.;:!?()\[\]。；：！？（）]")
LIST_SEPARATOR_RE = re.compile(r"[,，、]")
# Words that lead into a list after a comma: in "X, including A, B and C", X isn't one of the items. "incl." and
# "e.g." need no entry: their period ends the clause, which keeps X out of the list too.
LIST_LEAD_INS = ("including", "such", "like")


def outside_lists(text: str) -> str:
    """Text from keyword_text() without the items of its lists (#51).

    A keyword in a list of what a repo covers says less about it than one that says what it is. A clause is
    a list when commas split it into three or more parts, or into two with "and" or "or" among the first four
    words after the comma. The items are the two words before each comma and the two after it, and in the last
    part, the words through two past that "and" or "or". In "X, including A, B and C", X leads into the list
    and isn't an item.
    """
    kept_clauses = []
    for clause in CLAUSE_END_RE.split(text):
        parts = [part.split() for part in LIST_SEPARATOR_RE.split(clause)]
        joint = next((position for position, word in enumerate(parts[-1][:4]) if word in ("and", "or")), None)
        if len(parts) < 3 and not (len(parts) == 2 and joint is not None):
            kept_clauses.append(clause)
            continue
        led_in = bool(parts[1]) and parts[1][0] in LIST_LEAD_INS
        kept_parts = []
        for index, words in enumerate(parts):
            first, last = index == 0, index == len(parts) - 1
            items: set[int] = set()  # positions of the words that are list items
            if not first:
                items.update(range(joint + 3 if last and joint is not None else 2))
            if not last and not (first and led_in):
                items.update(range(len(words) - 2, len(words)))
            kept_parts.append(" ".join(word for position, word in enumerate(words) if position not in items))
        kept_clauses.append(" , ".join(kept_parts))
    return " . ".join(kept_clauses)


def read_as_meant(text: str) -> str:
    """Text from keyword_text() with each name and phrase in READ_AS replaced by what it means."""
    for phrase, meaning in READ_AS.items():
        text = keyword_regex((phrase,)).sub(meaning, text)
    return text


def without_asset_classes(text: str) -> str:
    return keyword_regex(ASSET_CLASS_KEYWORDS).sub(" ", text)


def section_scores(repo: dict[str, Any]) -> dict[str, int]:
    """Points for each section the repo's name, description and topics name, in SECTION_RULES order (#51).

    A section scores TEXT_POINTS if the name or description names it outside a list (see outside_lists()),
    LIST_POINTS if only inside one, and TOPIC_POINTS more if a topic names it too. Topics alone score a section
    only when TOPICS_TO_FILE of them name it. When the text names three or more asset classes, those in its
    lists count nothing, and when the topics do, none of theirs count: such a repo covers many markets and
    isn't about one. Fallback keywords score only when nothing else does, and only in the name and description.
    """
    name = keyword_text((repo.get("full_name") or "").rsplit("/", 1)[-1])
    # The name is a clause of its own, so a list that opens the description doesn't take its words as items
    text = read_as_meant(f"{name}. {keyword_text(repo.get('description') or '')}")
    outside = outside_lists(text)
    if lists_asset_classes(text):
        text = without_asset_classes(text)
    topics = [read_as_meant(keyword_text(topic)) for topic in repo.get("topics") or []]
    if lists_asset_classes(" , ".join(topics)):
        topics = [without_asset_classes(topic) for topic in topics]

    scores: dict[str, int] = {}
    for rule in SECTION_RULES:
        if rule.matches(outside) or rule.matches_name(name):
            points = TEXT_POINTS
        elif rule.matches(text):
            points = LIST_POINTS
        else:
            points = 0
        naming = sum(1 for topic in topics if rule.matches(topic) or rule.matches_name(topic))
        if points or naming >= TOPICS_TO_FILE:
            scores[rule.section] = points + (TOPIC_POINTS if naming else 0)
    if not scores:
        for rule in SECTION_RULES:
            if rule.fallback_keywords and mentions(outside, *rule.fallback_keywords):
                scores[rule.section] = TEXT_POINTS
            elif rule.fallback_keywords and mentions(text, *rule.fallback_keywords):
                scores[rule.section] = LIST_POINTS
    return scores


def classify_repo(repo: dict[str, Any], curated: dict[str, str] | None = None) -> str:
    full_name = (repo.get("full_name") or "").strip().lower()

    # Ground truth overrides from curated_mappings.json take highest priority
    if curated and full_name in curated:
        return curated[full_name]

    if repo.get("type") == "paper" or repo.get("source") in ("arxiv", "scholar"):
        return "Research Papers & Articles"
    if repo.get("source") == "huggingface" or repo.get("type") in ("huggingface", "huggingface_dataset"):
        return "AI Models & Datasets"

    scores = section_scores(repo)
    if "Source Lists" in scores:
        return "Source Lists"  # a list names the sections it covers, so they don't say where it goes
    if not scores:
        return "Candidates to Review"
    # The highest score wins. Scores are in SECTION_RULES order, and max() keeps the first of equal ones.
    return max(scores, key=scores.__getitem__)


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
    stars = repo.get("stargazers_count") or repo.get("stars") or 0
    open_issues = repo.get("open_issues_count") or 0
    pushed_days = days_since(repo.get("pushed_at"))
    recency_score = max(0.0, 1.0 - pushed_days / MAX_DAYS_SINCE_PUSH)
    
    # Give priority boost for repos coming from seed source extraction
    boost = 0.0
    if repo.get("seed_discovered", False):
        boost = 500.0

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


def finalize_categories(
    grouped: dict[str, dict[str, dict[str, Any]]], curated: dict[str, str], pinned_papers: Iterable[str] = ()
) -> dict[str, list[dict[str, Any]]]:
    """Sort each category by score, best first, and cut public ones to their limit.

    Sections in LONGER_CATEGORIES are cut to their limit there, other public sections to CATEGORY_LIMIT, and
    Candidates to Review isn't cut. Repos whose lower-case name is in `curated` (#30), and papers whose arXiv
    id is in `pinned_papers` (#58), are never cut: the other entries fill the places left, so a section goes
    past its limit only when more entries than that are pinned in it. Each section stays in score order.
    """
    pinned_urls = {arxiv_url(arxiv_id) for arxiv_id in pinned_papers}
    final: dict[str, list[dict[str, Any]]] = {}
    for category, repos_by_url in grouped.items():
        repos = sorted(repos_by_url.values(), key=repo_score, reverse=True)
        if category in INTERNAL_CATEGORIES:
            final[category] = repos
            continue
        limit = LONGER_CATEGORIES.get(category, CATEGORY_LIMIT)
        pinned = [(repo.get("full_name") or "").strip().lower() in curated or repo.get("html_url") in pinned_urls
                  for repo in repos]
        room = limit - sum(pinned)
        kept: list[dict[str, Any]] = []
        for repo, is_pinned in zip(repos, pinned):
            if is_pinned:
                kept.append(repo)
            elif room > 0:
                kept.append(repo)
                room -= 1
        final[category] = kept
    return final


def collect_repositories(skip_search: bool = False) -> dict[str, list[dict[str, Any]]]:
    headers = github_headers()
    curated_map, curated_seeds, curated_ids = load_curated_mappings()
    pinned_papers = load_pinned_papers()
    # Seed lists always belong in Source Lists, even when seed discovery can't run,
    # so they are never classified into a second category by keyword.
    for seed_name in load_seed_repo_names():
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
        meta.setdefault("seed_discovered", True)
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
    for old_name, new_name in renamed.items():
        if old_name in curated_map and new_name not in curated_map:
            curated_map[new_name] = curated_map[old_name]
        # Seed links and curated keys that use the old name are handled under the new name.
        seen.add(old_name)
    if not skip_search:
        # Hugging Face needs no token, but only a run that searches looks anything up there (#33).
        refresh_huggingface_records(saved_records)

    for repo in saved_records:
        if is_bad_repo(repo, curated_map, curated_ids) or is_expired_scholar_result(repo):
            continue
        url = repo.get("html_url")
        if not url:
            continue
        full_name = (repo.get("full_name") or "").strip().lower()
        category = classify_repo(repo, curated_map)
        if category not in grouped:
            grouped[category] = {}
        grouped[category][url] = repo

        if repo.get("type") == "github":
            stars = repo.get("stargazers_count") or repo.get("stars") or 0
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
                    full_name = repo.get("full_name")
                    html_url = repo.get("html_url")
                    if not full_name or not html_url or is_bad_repo(repo, curated_map, curated_ids):
                        continue
                    norm_name = full_name.strip().lower()
                    if norm_name in seen or html_url in seen:
                        continue
                    assigned_cat = classify_repo(repo, curated_map)
                    if assigned_cat not in grouped:
                        grouped[assigned_cat] = {}
                    seen.add(norm_name)
                    seen.add(html_url)
                    grouped[assigned_cat][html_url] = repo
                time.sleep(2.5)

        # 3. Seed Sources Discovery
        if not get_api_key("GITHUB_TOKEN"):
            print("Skipping seed source discovery because GITHUB_TOKEN is not set in env or api_keys.json.", file=sys.stderr)
        else:
            seed_sources = load_seed_sources()
            discovered: dict[str, dict[str, Any]] = {}
            for seed_url in seed_sources:
                parsed = repo_api_path(seed_url)
                if not parsed:
                    continue
                owner, repo = parsed
                print(f"Reading seed source: {owner}/{repo}", file=sys.stderr)
                seed_meta = fetch_repo_metadata(owner, repo, headers)
                if not seed_meta:
                    continue
                if has_taken_curated_name(seed_meta, curated_ids):
                    # The curated list was renamed and another repo took this name (#44): it isn't the list to read.
                    print(f"::warning::Seed list {owner}/{repo} now belongs to another repo, which isn't listed or "
                          "read in its place. Update or remove it in data/seed_sources.txt and "
                          "data/curated_mappings.json.", file=sys.stderr)
                    continue
                
                # Record the seed source itself, keyed by its canonical URL so it replaces the saved copy
                seed_normalized = f"https://github.com/{owner}/{repo}"
                seed_meta.setdefault("type", "github")
                grouped["Source Lists"][seed_meta.get("html_url") or seed_normalized] = seed_meta
                seen.add(f"{owner}/{repo}".lower())
                seen.add(seed_normalized)

                readme_text = fetch_readme_text(owner, repo, headers)
                for link_type, linked_url, link_id in extract_links(readme_text):
                    if link_type == "github" and linked_url == seed_normalized:
                        continue
                    
                    # Use a unique identifier key mapping to the type
                    unique_key = f"{link_type}:{link_id}"
                    if unique_key not in discovered:
                        discovered[unique_key] = {"type": link_type, "url": linked_url, "id": link_id, "count": 1}
                    else:
                        discovered[unique_key]["count"] += 1
                time.sleep(1.5)

            # Look the linked repos up with GraphQL, 50 to a query, and the linked arXiv papers with arXiv's API,
            # many to a request. Saved papers and models are in `seen` under the page they're listed at, so
            # they aren't looked up again (#28).
            repo_names = sorted({item["id"].lower() for item in discovered.values()
                                 if item["type"] == "github" and item["id"].lower() not in seen})
            linked_repos = fetch_repos_graphql(repo_names, headers)
            found = sum(1 for meta in linked_repos.values() if meta)
            print(f"Looked up {len(repo_names)} GitHub repos linked from seed lists: {found} found, "
                  f"{len(linked_repos) - found} not found, {len(repo_names) - len(linked_repos)} lookups failed",
                  file=sys.stderr)
            arxiv_ids = [item["id"] for item in discovered.values()
                         if item["type"] == "arxiv" and arxiv_url(item["id"]) not in seen]
            # Pinned papers that aren't saved, and that no list links, are looked up in the same requests (#58).
            pinned_ids = [arxiv_id for arxiv_id in pinned_papers
                          if arxiv_url(arxiv_id) not in seen and f"arxiv:{arxiv_id}" not in discovered]
            print(f"Looking up {len(arxiv_ids)} arXiv papers linked from seed lists and {len(pinned_ids)} pinned ones",
                  file=sys.stderr)
            papers = fetch_arxiv_papers(arxiv_ids + pinned_ids)
            for arxiv_id in pinned_ids:
                meta = papers.get(arxiv_id)
                if meta:
                    grouped["Research Papers & Articles"][meta["html_url"]] = meta
                    seen.add(meta["html_url"])

            for unique_key, item in discovered.items():
                link_type = item["type"]
                link_id = item["id"]

                if link_type == "github":
                    meta = linked_repos.get(link_id.lower())
                    if not meta or is_bad_repo(meta, curated_map, curated_ids):
                        continue
                    meta["type"] = "github"
                    meta["seed_discovered"] = True
                    category = classify_repo(meta, curated_map)
                    html_url = meta.get("html_url")
                    if category not in grouped:
                        grouped[category] = {}
                    grouped[category][html_url] = meta
                    seen.add(link_id.lower())
                    if html_url:
                        seen.add(html_url)
                elif link_type == "arxiv":
                    meta = papers.get(link_id)
                    if not meta:
                        continue
                    meta["seed_discovered"] = True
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
                    meta["seed_discovered"] = True
                    category = "AI Models & Datasets"
                    grouped[category][page_url] = meta
                    seen.add(page_url)

            for arxiv_id in pinned_papers:
                if arxiv_url(arxiv_id) not in seen:
                    print(f"Pinned paper {arxiv_id} isn't listed: arXiv didn't return it", file=sys.stderr)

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
                    res["search_keyword"] = kw
                    res["seed_discovered"] = True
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
            new_name = (meta.get("full_name") or "").strip().lower()
            if new_name and new_name != norm_name:
                # Curated under an old name: keep the curated treatment for the new one.
                curated_map.setdefault(new_name, target_cat)
            if is_bad_repo(meta, curated_map, curated_ids):
                if has_taken_curated_name(meta, curated_ids):
                    # Had the refresh found the curated repo by its id, this name would be in `seen`: the repo is
                    # gone, or that lookup failed or didn't run (#44).
                    print(f"::warning::Curated name {norm_name} now belongs to another repo, which isn't listed "
                          "in its place. Update or remove its entry in data/curated_mappings.json.", file=sys.stderr)
                continue
            meta["type"] = "github"
            meta["seed_discovered"] = True
            html_url = meta.get("html_url") or f"https://github.com/{owner}/{repo_name}"
            if target_cat not in grouped:
                grouped[target_cat] = {}
            grouped[target_cat][html_url] = meta
            seen.add(norm_name)
            seen.add(html_url)
            if new_name:
                seen.add(new_name)

    # The one place duplicates are resolved: one entry per repo id (or URL) across all categories.
    # A copy fetched in this run (search, seeds, curated pass) beats a stale saved copy. Then one
    # Hugging Face model (or dataset) is kept of those uploaded under the same name by different owners.
    grouped = drop_huggingface_copies(dedupe_repositories(grouped))
    # By now curated_map also holds the seed lists and the new names of renamed curated repos.
    final = finalize_categories(grouped, curated_map, pinned_papers)
    if not skip_search:
        describe_huggingface_entries(final)
    return final


def repo_to_markdown(repo: dict[str, Any]) -> str:
    name = clean_text(repo.get("full_name"))
    url = repo.get("html_url", "")
    desc = clean_text(repo.get("description")) or "No description provided."
    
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
        pushed_at = repo.get("pushed_at")
        pushed_date = pushed_at[:10] if pushed_at else "N/A"
        date_str = f" · published {pushed_date}" if pushed_date != "N/A" else ""
        return f"- [{name}]({url}) — {desc}{date_str}"

    language = repo.get("language") or "N/A"
    forks = repo.get("forks_count") or repo.get("forks") or 0
    stars = repo.get("stargazers_count") or repo.get("stars") or 0
    pushed_at = repo.get("pushed_at")
    pushed_date = pushed_at[:10] if pushed_at else "N/A"
    license_info = repo.get("license")
    if isinstance(license_info, str):
        license_name = license_info
    else:
        license_info = license_info or {}
        license_name = license_info.get("spdx_id") or license_info.get("name") or "N/A"

    return (
        f"- [{name}]({url}) — {desc} "
        f"`{language}` · ⭐ {stars:,} · forks {forks:,} · "
        f"updated {pushed_date} · license {license_name}"
    )


def generate_readme(grouped: dict[str, list[dict[str, Any]]]) -> str:
    now = dt.datetime.now(dt.UTC).strftime("%Y-%m-%d %H:%M UTC")

    # Leave out internal triage categories, and sections with no entries (#34): a link in the contents
    # shouldn't lead to an empty section
    public_grouped = {
        cat: repos for cat, repos in grouped.items()
        if cat not in INTERNAL_CATEGORIES and repos
    }

    contents = "\n".join(
        f"- [{category}](#{re.sub(r'[^a-z0-9 -]', '', category.lower()).replace(' ', '-')})"
        for category in public_grouped
    )

    lines: list[str] = [
        "# Awesome Quant",
        "",
        "A curated list of quantitative research, trading research, and market microstructure resources.",
        "",
        "The list is automatically refreshed from GitHub repository metadata.",
        "",
        "## Contents",
        "",
        contents,
        "",
    ]

    for category, repos in public_grouped.items():
        lines.append(f"## {category}")
        lines.append("")
        for repo in repos:
            lines.append(repo_to_markdown(repo))
        lines.append("")

    lines.extend(
        [
            "## Contribution Guidelines",
            "",
            "Pull requests are welcome.",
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
            stars = repo.get("stargazers_count") or repo.get("stars") or 0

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
                "seed_discovered": repo.get("seed_discovered"),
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
        stars = repo.get("stargazers_count") or repo.get("stars") or 0
        forks = repo.get("forks_count") or repo.get("forks") or 0
        license_info = repo.get("license")
        if isinstance(license_info, str):
            license_id = license_info
        else:
            license_id = (license_info or {}).get("spdx_id")

        compact_candidates.append({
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
        })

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
    if not compact_candidates:
        cand_md_lines.append("_No candidates pending review._\n")
    else:
        for c in compact_candidates:
            cand_md_lines.append(
                f"- [{c.get('full_name')}]({c.get('html_url')}) — {c.get('description')} "
                f"`{c.get('language') or 'N/A'}` · ⭐ {c.get('stars', 0):,} · updated {(c.get('pushed_at') or 'N/A')[:10]}"
            )
        cand_md_lines.append("")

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

    grouped = collect_repositories(skip_search=args.skip_search)
    readme = generate_readme(grouped)

    if args.check:
        print(readme)
        return

    README_PATH.write_text(readme, encoding="utf-8")
    save_data(grouped)

    print(f"Updated {README_PATH}")
    print(f"Saved metadata to {DATA_PATH}")
    print(f"Saved internal candidates to {CANDIDATES_JSON_PATH} and {CANDIDATES_MD_PATH}")


if __name__ == "__main__":
    main()
