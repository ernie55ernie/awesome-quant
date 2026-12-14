"""
Classification for update_readme.py (#65): the domain check, which keeps repos about quantitative finance, and the
section rules, which file a repo under the section its name, description and topics score highest for (#51).

update_readme.py's is_bad_repo() uses the domain check, and reads its negative keywords with repo_keyword_text() and
mentions().
"""

from __future__ import annotations

import functools
import re
from dataclasses import dataclass
from typing import Any

from scripts.text_utils import clean_text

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
    """Validates that a repository belongs to quantitative finance, trading, or market analysis.

    A Hugging Face model or dataset is read as a repo is, by its id and description, which is its card's summary.
    is_bad_repo() asks this only of the ones Hugging Face's search finds (#15).
    """
    if repo.get("type") == "paper" or repo.get("source") in ("arxiv", "scholar"):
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
    # With the keywords of Transaction Cost Analysis (TCA) & Market Impact, a section of its own until #15
    SectionRule("Market Microstructure",
                ("microstructure", "order book", "imbalance", "transaction cost analysis", "market impact",
                 "slippage model*", "tca")),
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
    # With the keywords of Interview / Learning, a section of its own until #15
    SectionRule("Academic Resources",
                ("course", "book", "cookbook", "handbook", "notebook", "academic", "interview", "tutorial"),
                fallback_keywords=("paper", "learn")),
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
