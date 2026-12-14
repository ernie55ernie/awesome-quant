#!/usr/bin/env python3
"""
Tests for classify.py, the domain check and section rules that update_readme.py uses (#65):
1. Keyword rules match whole words in the repo name and description, not the owner's name, with hyphens and
   underscores read as spaces and Chinese characters as word breaks. Every rule files a repo, and specific rules
   come before general ones (#26).
2. A repo is filed under the section its name, description and topics score highest for, and a tie goes to the
   section listed first. A keyword in a list counts less than one outside it, and an asset class in a list of three
   or more counts nothing. A topic adds to a section the text names, but topics file a repo by themselves only when
   two name the same section. Generic words decide only when nothing else does, and a list goes to Source Lists
   whatever it lists. Each keyword files a repo by itself (#51).
3. Names and phrases are read as what they mean: scikit-learn isn't a lesson, Alpha Vantage sells market data, paper
   trading isn't a paper, an automated market maker is DeFi's, "non-options" aren't options, and NetFPGA is an FPGA
   platform (#51, #69).
4. The repos the TCA searches find pass the domain check and are filed under Market Microstructure, which took in
   TCA's section and its keywords (#67, #15).
5. The domain check reads "_" as a space, as the section rules do, and the curated lookup keeps the real name (#73).
   It reads a repo's topics too, with "-" read as a space. A topic counts if any of its finance keywords isn't one of
   the four too broad for a topic: finance, broker, econometrics and causal inference. A finance topic also lets an
   awesome list in (#70).
6. The keywords of Interview / Learning file a repo under Academic Resources, which took in the section (#15).

test_update_readme.py tests them with the run's curated mappings, searches and filters.
"""

import re
import sys
import unittest
from pathlib import Path

# Add repo root to sys.path
_repo_root = Path(__file__).resolve().parent.parent
if str(_repo_root) not in sys.path:
    sys.path.insert(0, str(_repo_root))

import scripts.classify as cl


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
         "Market Microstructure"),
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
        ("dev/quant-interview-prep", "Practice questions for quant trading interviews", "Academic Resources"),
    ]

    def assert_classified(self, cases):
        for full_name, description, category in cases:
            with self.subTest(repo=full_name):
                repo = {"full_name": full_name, "description": description}
                self.assertEqual(cl.classify_repo(repo, {}), category)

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
                self.assertEqual(cl.mentions(cl.keyword_text(text), keyword), matches)

    def test_the_owner_is_not_read(self):
        repo = {"full_name": "grahammccain/chart-library-mcp", "description": "MCP server for Chart Library"}
        self.assertEqual(cl.repo_keyword_text(repo), "chart library mcp mcp server for chart library")


class TestSectionScores(unittest.TestCase):
    """A repo is filed under the section its name, description and topics score highest for (#51)."""

    # The repos from #51, with their real descriptions and topics. The first three name markets and no section,
    # so no score files them: they're curated (see test_repos_no_section_scores_for_are_curated in
    # test_update_readme.py).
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
        "Market Microstructure": ("Market microstructure", "Order book replay", "Order flow imbalance",
                                  "Transaction cost analysis", "Market impact", "Slippage models", "TCA reports"),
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
                               "Academic", "Code for a paper", "Interview questions", "Tutorials", "Learn to trade"),
        "Source Lists": ("A curated list", "An awesome list"),
        "Utilities": ("Indicators", "Technical analysis", "A library", "Utils", "Utility", "Utilities"),
    }

    def assert_classified(self, cases):
        for full_name, description, topics, section in cases:
            with self.subTest(repo=full_name, description=description, topics=topics):
                repo = {"full_name": full_name, "description": description, "topics": topics}
                self.assertEqual(cl.classify_repo(repo, {}), section)

    def test_repos_from_the_issue(self):
        self.assert_classified(self.ISSUE_EXAMPLES)

    def test_repos_the_tca_searches_find_are_filed_there(self):
        """The phrase searches for TCA find these repos. Their real names, descriptions and topics pass the domain
        check and file them under Market Microstructure, which took in TCA's section and its keywords, so they're
        listed there once the run finds them (#67, #15)."""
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
                self.assertTrue(cl.is_domain_relevant(repo))
                self.assertEqual(cl.classify_repo(repo, {}), "Market Microstructure")

    def test_each_keyword_files_a_repo_by_itself(self):
        self.assert_classified([("dev/example", description, [], section)
                                for section, descriptions in self.KEYWORD_EXAMPLES.items()
                                for description in descriptions])

    def test_every_keyword_has_an_example(self):
        for rule in cl.SECTION_RULES:
            texts = [cl.keyword_text(description) for description in self.KEYWORD_EXAMPLES.get(rule.section, ())]
            for keyword in rule.keywords + rule.fallback_keywords:
                with self.subTest(section=rule.section, keyword=keyword):
                    self.assertTrue(any(cl.mentions(text, keyword) for text in texts))
            for first, second in rule.pairs:
                for words, partners in ((first, second), (second, first)):
                    for word in words:
                        with self.subTest(section=rule.section, keyword=word):
                            self.assertTrue(any(cl.mentions(text, word) and cl.mentions(text, *partners)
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
        texts = [cl.keyword_text(description) for _, description, _, _ in cases]
        for phrase in cl.READ_AS:
            with self.subTest(phrase=phrase):
                self.assertTrue(any(cl.mentions(text, phrase) for text in texts))

    def test_a_keyword_in_a_list_counts_less_than_one_outside(self):
        toolkit = {"full_name": "dev/example",
                   "description": "Alpha research toolkit: backtesting, risk models and portfolio optimization"}
        self.assertEqual(cl.section_scores(toolkit), {"Backtesting": 1, "Alpha Research": 2,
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
            return re.findall(r"\w+", cl.outside_lists(cl.keyword_text(text)))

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
            # Notebooks tie with indicators, and Academic Resources comes first
            ("tradingeconomics/notebooks",
             "Trading Economics Python Jupyter Notebooks showcase how everyone can make insights and data science. "
             "Trading Economics has more than 20 million indicators from 196 countries plus historical, delayed and "
             "live quotes for exchange rates, stocks, indexes, bonds and commodity prices",
             [], "Academic Resources"),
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


class TestDomainCheck(unittest.TestCase):
    """The domain check keeps a repo whose name, description or topics name finance (#70, #73)."""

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
                self.assertTrue(cl.is_domain_relevant({"full_name": full_name, "description": description}))

        unrelated = {"full_name": "dev/json_parser", "description": None}
        self.assertFalse(cl.is_domain_relevant(unrelated))
        self.assertTrue(cl.is_domain_relevant(unrelated, {"dev/json_parser": "Utilities"}))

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
                self.assertTrue(cl.is_domain_relevant(found))
                self.assertFalse(cl.is_domain_relevant(dict(found, topics=[])))

        # RLQuant's description would let it in by itself, so the case keeps only the topic, whose first finance
        # word, "finance", is too broad
        rlquant = repo("yuriak/RLQuant", None, ["finance-market-trading"])
        with self.subTest(repo=rlquant["full_name"]):
            self.assertTrue(cl.is_domain_relevant(rlquant))
            self.assertFalse(cl.is_domain_relevant(dict(rlquant, topics=[])))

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
                self.assertFalse(cl.is_domain_relevant(found))

    def test_the_domain_check_reads_a_hugging_face_entry_as_a_repo(self):
        """A Hugging Face model or dataset is read as a repo is, by its id and its description, which is its card's
        summary, or empty until the entry is listed. Hugging Face's search found the first by the keyword "SABR
        model", a seed list links the second, and the searches found the rest (#15)."""
        def entry(hf_id, description="", kind="huggingface"):
            return {"type": kind, "source": "huggingface", "full_name": hf_id, "description": description}

        singer = entry("mmaluchnick/sabrina-carpenter-flux-model")
        self.assertFalse(cl.is_domain_relevant(singer))
        self.assertFalse(cl.is_domain_relevant(dict(singer, description="You should use sabrina to trigger the image "
                                                                         "generation.")))
        benchmark = entry("ByteSeedXpert/FinSearchComp", kind="huggingface_dataset")
        self.assertFalse(cl.is_domain_relevant(benchmark))
        self.assertTrue(cl.is_domain_relevant(dict(benchmark, description="A benchmark for evaluating financial "
                                                                           "search and reasoning.")))
        for hf_id in ("VedantPadwal/quantitative-finance-reasoning", "gandush/nyse-market-microstructure-32",
                      "ParallelLLC/algorithmic_trading",
                      "salarking/Multi-Agent_Reinforcement_Learning_Trading_System_Models"):
            with self.subTest(hf_id=hf_id):
                self.assertTrue(cl.is_domain_relevant(entry(hf_id)))


if __name__ == "__main__":
    unittest.main()
