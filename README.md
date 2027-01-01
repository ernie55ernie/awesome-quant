<!-- Generated every day by scripts/update_readme.py, so edits to this file are lost. To change the list, see CONTRIBUTING.md. -->

# Awesome Quant

A curated list of quantitative research, trading research, and market microstructure resources.

**Repos by language:** [`Python`](LANGUAGES.md#python) 241 · [`C++`](LANGUAGES.md#c) 15 · [`Rust`](LANGUAGES.md#rust) 19 · [`Julia`](LANGUAGES.md#julia) 1 · [`Go`](LANGUAGES.md#go) 12 · [all languages](LANGUAGES.md)

The list is automatically refreshed from GitHub repository metadata.

Each repo's entry names its license: *no license* means the repo has no license file, which [generally means](https://choosealicense.com/no-permission/) no permission to use, modify or share its code, and *custom license* means GitHub couldn't match its license to a standard one.

## Contents

- [Core Engines & Platforms](#core-engines--platforms)
  - [Research Frameworks](#research-frameworks)
  - [Backtesting](#backtesting)
  - [Simulation & Synthetic Data](#simulation--synthetic-data)
  - [Execution and HFT](#execution-and-hft)
  - [Hardware Acceleration (FPGA & GPU)](#hardware-acceleration-fpga--gpu)
  - [Brokerage & Exchange APIs (Execution Frameworks)](#brokerage--exchange-apis-execution-frameworks)
  - [Utilities](#utilities)
- [Alpha, Strategies & Microstructure](#alpha-strategies--microstructure)
  - [Alpha Research](#alpha-research)
  - [Statistical Arbitrage](#statistical-arbitrage)
  - [Event-Driven Trading](#event-driven-trading)
  - [Market Making & Liquidity Provision](#market-making--liquidity-provision)
  - [Factor Investing & Smart Beta](#factor-investing--smart-beta)
  - [Market Microstructure](#market-microstructure)
- [Modern AI & Foundation Models](#modern-ai--foundation-models)
  - [Machine Learning for Trading](#machine-learning-for-trading)
  - [Reinforcement Learning for Trading](#reinforcement-learning-for-trading)
  - [Financial NLP (Traditional)](#financial-nlp-traditional)
  - [LLM / AI Agents for Finance](#llm--ai-agents-for-finance)
  - [AI Models & Datasets](#ai-models--datasets)
  - [Time Series Analysis & Econometrics](#time-series-analysis--econometrics)
- [Asset Class Specialties & Pricing](#asset-class-specialties--pricing)
  - [Derivatives & Options Pricing](#derivatives--options-pricing)
  - [Fixed Income & Credit Models](#fixed-income--credit-models)
  - [Foreign Exchange (FX) & Commodities](#foreign-exchange-fx--commodities)
  - [Crypto Quant](#crypto-quant)
  - [DeFi & MEV](#defi--mev)
- [Portfolio Construction & Risk Management](#portfolio-construction--risk-management)
  - [Portfolio Optimization](#portfolio-optimization)
  - [Risk Modeling](#risk-modeling)
  - [Performance Analytics & Attribution](#performance-analytics--attribution)
- [Market Data & Infrastructure](#market-data--infrastructure)
  - [Data and Feeds](#data-and-feeds)
  - [Alternative Data & Web Scraping](#alternative-data--web-scraping)
  - [Time-Series Databases & Data Infrastructure](#time-series-databases--data-infrastructure)
  - [Financial Visualization & Dashboards](#financial-visualization--dashboards)
- [Research, Papers & Career](#research-papers--career)
  - [Research Papers & Articles](#research-papers--articles)
  - [Academic Resources](#academic-resources)
  - [Quantum Finance](#quantum-finance)
  - [Source Lists](#source-lists)

## Core Engines & Platforms

### Research Frameworks

- [vnpy/vnpy](https://github.com/vnpy/vnpy) — 基于Python的开源量化交易平台开发框架 `Python` · ⭐ 46,947 · forks 12,687 · updated 2026-12-22 · license MIT
- [bbfamily/abu](https://github.com/bbfamily/abu) — 阿布量化交易系统(股票，期权，期货，比特币，机器学习) 基于python的开源量化交易，量化投资架构 `Python` · ⭐ 19,507 · forks 4,817 · updated 2026-10-16 · license GPL-3.0
- [yutiansut/QUANTAXIS](https://github.com/yutiansut/QUANTAXIS) — QUANTAXIS 支持任务调度 分布式部署的 股票/期货/期权 数据/回测/模拟/交易/可视化/多账户 纯本地量化解决方案 `Python` · ⭐ 11,462 · forks 3,481 · updated 2026-09-18 · license MIT
- [StockSharp/StockSharp](https://github.com/StockSharp/StockSharp) — Algorithmic trading and quantitative trading open source platform to develop trading robots (stock markets, forex, crypto, bitcoins, and options). `C#` · ⭐ 11,341 · forks 2,349 · updated 2027-01-01 · custom license
- [wondertrader/wondertrader](https://github.com/wondertrader/wondertrader) — WonderTrader——量化研发交易一站式框架 `C++` · ⭐ 6,501 · forks 1,208 · updated 2026-09-01 · license MIT
- [zvtvz/zvt](https://github.com/zvtvz/zvt) — modular quant framework. `Python` · ⭐ 4,386 · forks 1,018 · updated 2026-07-01 · license MIT
- [LLMQuant/quant-mind](https://github.com/LLMQuant/quant-mind) — QuantMind is an open source agent-native knowledge extraction and retrieval framework for quantitative finance. `Python` · ⭐ 3,319 · forks 532 · updated 2026-08-15 · license MIT
- [akfamily/akquant](https://github.com/akfamily/akquant) — AKQuant is a high-performance quantitative research and trading framework built on Rust and Python! 开源量化回测框架 `Python` · ⭐ 2,757 · forks 372 · updated 2026-12-31 · license MIT
- [coding-kitties/investing-algorithm-framework](https://github.com/coding-kitties/investing-algorithm-framework) — Framework for quantitative trading. Complete framework for development, backtesting, and deploying automated trading algorithms and trading bots. `Python` · ⭐ 2,327 · forks 341 · updated 2026-12-29 · license Apache-2.0
- [foolcage/fooltrader](https://github.com/foolcage/fooltrader) — quant framework for stock `Python` · ⭐ 1,201 · forks 323 · updated 2023-05-22 · license MIT
- [joshuaulrich/quantmod](https://github.com/joshuaulrich/quantmod) — Quantitative Financial Modelling Framework `R` · ⭐ 912 · forks 237 · updated 2026-11-22 · license GPL-3.0
- [jsmidt/QuantPy](https://github.com/jsmidt/QuantPy) — A framework for quantitative finance In python. `Python` · ⭐ 1,103 · forks 140 · updated 2023-05-25 · license BSD-4-Clause
- [kkyon/botflow](https://github.com/kkyon/botflow) — Python Fast Dataflow programming framework for Data pipeline work( Web Crawler,Machine Learning,Quantitative Trading.etc) `Python` · ⭐ 1,195 · forks 101 · updated 2026-02-03 · custom license
- [paulran/aioquant](https://github.com/paulran/aioquant) — Asynchronous event I/O driven quantitative trading framework. `Python` · ⭐ 502 · forks 383 · updated 2025-05-26 · license MIT
- [chenzifan1995/gnn-credit-fraud-networks](https://github.com/chenzifan1995/gnn-credit-fraud-networks) — A comprehensive research and engineering framework demonstrating how GNNs can model credit risk and detect fraud in complex financial networks. `Python` · ⭐ 1,001 · forks 6 · updated 2025-10-22 · custom license
- [tradingstrategy-ai/trading-strategy](https://github.com/tradingstrategy-ai/trading-strategy) — Python framework for quantitative financial analysis and trading algorithms on decentralised exchanges `Python` · ⭐ 387 · forks 67 · updated 2026-12-11 · custom license
- [mirror29/inalpha](https://github.com/mirror29/inalpha) — Open-source professional quant agent framework. `Python` · ⭐ 57 · forks 18 · updated 2026-11-16 · license AGPL-3.0
- [OpenQML-org/OpenQML](https://github.com/OpenQML-org/OpenQML) — Open-source Python library for quantum AI research, quantum-classical model training, quantitative finance, and cross-framework circuit conversion. `Python` · ⭐ 325 · forks 6 · updated 2026-12-31 · license Apache-2.0
- [arteemg/AutoHypothesis](https://github.com/arteemg/AutoHypothesis) — Open-source framework for agentic quantitative finance research. `Python` · ⭐ 75 · forks 14 · updated 2026-04-29 · no license
- [ChungKit-WAN/Quant-research-lab](https://github.com/ChungKit-WAN/Quant-research-lab) — Python framework for monthly sector ETF allocation and multifactor stock backtesting, with transaction-cost accounting and separate Chinese and English research reports. `Python` · ⭐ 161 · forks 32 · updated 2026-10-21 · no license

### Backtesting

The table compares how some leading engines, from this section and others, run a backtest. A *vectorized* engine computes a strategy over a whole price history at once. An *event-driven* one feeds the strategy one bar or event at a time, as live trading would. A *tick and order book* one can replay every trade and quote, and fill orders against an order book rebuilt from Level 2 or Level 3 data. Each claim links to the page that makes it, and a dash under Live trading means the engine's pages don't say you can trade live with it.

| Engine | Approach | Strategies in | Live trading | Stars | Updated | License |
| --- | --- | --- | --- | ---: | --- | --- |
| [polakowo/vectorbt](https://github.com/polakowo/vectorbt) | [Vectorized](https://github.com/polakowo/vectorbt/blob/master/README.md) | [Python](https://github.com/polakowo/vectorbt/blob/master/README.md) | — | 10,392 | 2026-12-28 | custom license |
| [vnpy/vnpy](https://github.com/vnpy/vnpy) | [Event-driven](https://github.com/vnpy/vnpy/blob/master/README_ENG.md) | [Python](https://github.com/vnpy/vnpy/blob/master/README_ENG.md) | [Yes](https://github.com/vnpy/vnpy/blob/master/README_ENG.md) | 46,947 | 2026-12-22 | MIT |
| [mementum/backtrader](https://github.com/mementum/backtrader) | [Event-driven](https://www.backtrader.com/docu/quickstart/quickstart/) | [Python](https://github.com/mementum/backtrader/blob/master/README.rst) | [Yes](https://github.com/mementum/backtrader/blob/master/README.rst) | 23,999 | 2024-08-19 | GPL-3.0 |
| [QuantConnect/Lean](https://github.com/QuantConnect/Lean) | [Event-driven](https://github.com/QuantConnect/Lean/blob/master/readme.md) | [Python, C#](https://github.com/QuantConnect/Lean) | [Yes](https://github.com/QuantConnect/Lean/blob/master/readme.md) | 23,254 | 2026-12-31 | Apache-2.0 |
| [quantopian/zipline](https://github.com/quantopian/zipline) | [Event-driven](https://github.com/quantopian/zipline/blob/master/README.rst) | [Python](https://github.com/quantopian/zipline/blob/master/README.rst) | — | 20,355 | 2024-02-13 | Apache-2.0 |
| [kernc/backtesting.py](https://github.com/kernc/backtesting.py) | [Event-driven](https://kernc.github.io/backtesting.py/doc/backtesting/backtesting.html#backtesting.backtesting.Strategy.next) | [Python](https://github.com/kernc/backtesting.py/blob/master/README.md) | — | 9,589 | 2026-08-05 | AGPL-3.0 |
| [nautechsystems/nautilus_trader](https://github.com/nautechsystems/nautilus_trader) | [Tick and order book](https://github.com/nautechsystems/nautilus_trader/blob/develop/README.md) | [Python, Rust](https://github.com/nautechsystems/nautilus_trader/blob/develop/README.md) | [Yes](https://github.com/nautechsystems/nautilus_trader/blob/develop/README.md) | 33,038 | 2027-01-01 | LGPL-3.0 |
| [nkaz001/hftbacktest](https://github.com/nkaz001/hftbacktest) | [Tick and order book](https://github.com/nkaz001/hftbacktest/blob/master/README.rst) | [Python, Rust](https://github.com/nkaz001/hftbacktest/blob/master/README.rst) | [Rust only](https://github.com/nkaz001/hftbacktest/blob/master/README.rst) | 5,306 | 2025-12-23 | MIT |

- [mementum/backtrader](https://github.com/mementum/backtrader) — Python Backtesting library for trading strategies `Python` · ⭐ 23,999 · forks 5,341 · updated 2024-08-19 · license GPL-3.0
- [QuantConnect/Lean](https://github.com/QuantConnect/Lean) — Lean Algorithmic Trading Engine by QuantConnect (Python, C#) `C#` · ⭐ 23,254 · forks 5,601 · updated 2026-12-31 · license Apache-2.0
- [quantopian/zipline](https://github.com/quantopian/zipline) — Zipline, a Pythonic Algorithmic Trading Library `Python` · ⭐ 20,355 · forks 5,066 · updated 2024-02-13 · license Apache-2.0
- [polakowo/vectorbt](https://github.com/polakowo/vectorbt) — The research engine that gives you an unfair advantage. Run thousands of trading ideas before others finish one. `Python` · ⭐ 10,392 · forks 1,444 · updated 2026-12-28 · custom license
- [kernc/backtesting.py](https://github.com/kernc/backtesting.py) — Backtest trading strategies in Python. `Python` · ⭐ 9,589 · forks 1,647 · updated 2026-08-05 · license AGPL-3.0
- [ricequant/rqalpha](https://github.com/ricequant/rqalpha) — A extendable, replaceable Python algorithmic backtest && trading framework supporting multiple securities `Python` · ⭐ 6,965 · forks 1,808 · updated 2026-12-30 · custom license
- [atilaahmettaner/tradingmcp](https://github.com/atilaahmettaner/tradingmcp) — MCP server for market analysis in AI assistants: quotes, options, smart-money analysis, walk-forward backtests and news sentiment for stocks, crypto, FX and metals. 13 tools. `Python` · ⭐ 5,438 · forks 1,047 · updated 2026-12-06 · license MIT
- [pst-group/pysystemtrade](https://github.com/pst-group/pysystemtrade) — Systematic Trading in python `Python` · ⭐ 3,771 · forks 1,121 · updated 2026-11-02 · license GPL-3.0
- [fasiondog/hikyuu](https://github.com/fasiondog/hikyuu) — An open-source, high-performance quantitative trading framework in C++/Python focused on strategy analysis and backtesting Trading model R&D · Ultra-fast engine · Efficient backtesting `C++` · ⭐ 3,901 · forks 897 · updated 2027-01-01 · license Apache-2.0
- [mhallsmoore/qstrader](https://github.com/mhallsmoore/qstrader) — QuantStart.com - QSTrader backtesting simulation engine. `Python` · ⭐ 3,502 · forks 928 · updated 2024-06-30 · license MIT
- [cuemacro/finmarketpy](https://github.com/cuemacro/finmarketpy) — Python library for backtesting trading strategies & analyzing financial markets (formerly pythalesians) `Python` · ⭐ 3,837 · forks 523 · updated 2026-04-16 · license Apache-2.0
- [pmorissette/bt](https://github.com/pmorissette/bt) — bt - flexible backtesting for Python `Python` · ⭐ 3,094 · forks 549 · updated 2026-12-31 · license MIT
- [letianzj/QuantResearch](https://github.com/letianzj/QuantResearch) — Quantitative analysis, strategies and backtests `Jupyter Notebook` · ⭐ 3,106 · forks 583 · updated 2023-08-26 · license MIT
- [barter-rs/barter-rs](https://github.com/barter-rs/barter-rs) — Open-source Rust framework for building event-driven live-trading & backtesting systems `Rust` · ⭐ 2,413 · forks 399 · updated 2026-08-24 · license MIT
- [blankly-finance/blankly](https://github.com/blankly-finance/blankly) — Easily build, backtest and deploy your algo in just a few lines of code. Trade stocks, cryptos, and forex across exchanges w/ one package. `Python` · ⭐ 2,489 · forks 309 · updated 2024-12-30 · license LGPL-3.0
- [Yvictor/TradingGym](https://github.com/Yvictor/TradingGym) — Trading and Backtesting environment for training reinforcement learning agent or simple rule base algo. `Python` · ⭐ 1,939 · forks 370 · updated 2024-02-11 · license MIT
- [BYTEX-TRADE/bytex](https://github.com/BYTEX-TRADE/bytex) — Event-driven algorithmic trading engine for .NET. `C#` · ⭐ 1,099 · forks 819 · updated 2026-12-31 · license Apache-2.0
- [enzoampil/fastquant](https://github.com/enzoampil/fastquant) — fastquant — Backtest and optimize your ML trading strategies with only 3 lines of code! `Jupyter Notebook` · ⭐ 1,768 · forks 258 · updated 2026-12-12 · license MIT
- [Heerozh/spectre](https://github.com/Heerozh/spectre) — GPU-accelerated Factors analysis library and Backtester `Python` · ⭐ 986 · forks 164 · updated 2026-12-21 · license GPL-3.0
- [santoshlite/EigenLedger](https://github.com/santoshlite/EigenLedger) — An Open Source Portfolio Backtesting Engine for Everyone \| 面向所有人的开源投资组合回测引擎 `Python` · ⭐ 1,088 · forks 132 · updated 2025-09-14 · license Apache-2.0

### Simulation & Synthetic Data

- [microsoft/MarS](https://github.com/microsoft/MarS) — MarS: a Financial Market Simulation Engine Powered by Generative Foundation Model `Python` · ⭐ 1,909 · forks 205 · updated 2026-12-22 · license MIT
- [LeonardoBerti00/DeepMarket](https://github.com/LeonardoBerti00/DeepMarket) — DeepMarket is a framework for performing Limit Order Book simulation with Deep Learning. `Python` · ⭐ 124 · forks 23 · updated 2026-11-26 · license MIT
- [braverock/blotter](https://github.com/braverock/blotter) — blotter provides transaction infrastructure for defining transactions, portfolios and accounts for trading systems and simulation. `R` · ⭐ 117 · forks 52 · updated 2024-12-14 · no license
- [Jackson-Wozniak/Stock-Market-Simulation](https://github.com/Jackson-Wozniak/Stock-Market-Simulation) — A virtual stock market and trading platform. Includes a fully simulated stock market, with dynamic price changes and news events. Simulation models a real calendar with time sped up `Java` · ⭐ 67 · forks 17 · updated 2026-08-15 · license MIT
- [NicolaNardino/TradingMachine](https://github.com/NicolaNardino/TradingMachine) — TradingMachine is a mini-trading system simulation, whose components (market data and order feeds, FIX acceptor and initiator, back-end for filled orders) interact by queues and topics. `Java` · ⭐ 43 · forks 17 · updated 2026-10-18 · no license
- [Talha-Tariq/poptions](https://github.com/Talha-Tariq/poptions) — Custom Python code for calculating the Probability of Profit (POP) for options trading strategies using Monte Carlo Simulations. `Python` · ⭐ 68 · forks 21 · updated 2026-01-08 · license MIT
- [Surbeivol/PythonMatchingEngine](https://github.com/Surbeivol/PythonMatchingEngine) — High performance trading Matching Engine / Market Simulator using Level 3 Market Data for realistic simulation of High Frequency Trading Strategies `Python` · ⭐ 139 · forks 27 · updated 2024-05-03 · license MIT
- [vivek-src/exchange-lab](https://github.com/vivek-src/exchange-lab) — A full-stack exchange simulation with an in-memory order book, matching engine, WebSocket-based market data, and a trading UI, built to study high-frequency trading systems. `TypeScript` · ⭐ 38 · forks 2 · updated 2026-09-08 · no license
- [jmcph4/PyOBSim](https://github.com/jmcph4/PyOBSim) — A Python module for market simulation `Python` · ⭐ 24 · forks 11 · updated 2026-06-29 · license MIT
- [ronilbhatia/EasyTrade](https://github.com/ronilbhatia/EasyTrade) — A clone of the popular stock-trading app Robinhood, allowing for the simulation of trades for all stocks listed on the NASDAQ and NYSE exchanges, using real-time market data `Ruby` · ⭐ 95 · forks 52 · updated 2023-01-19 · no license
- [hoangsonww/Stock-Market-Simulator](https://github.com/hoangsonww/Stock-Market-Simulator) — This repository hosts a Stock Market Simulation in Python, providing tools to mimic market behaviors, portfolio management, and trading strategies. `Python` · ⭐ 23 · forks 11 · updated 2023-03-27 · license EPL-2.0
- [JohnNay/predMarket](https://github.com/JohnNay/predMarket) — Computational simulation framework for analyzing trading behavior in climate prediction markets `HTML` · ⭐ 25 · forks 10 · updated 2020-07-12 · no license

### Execution and HFT

- [nautechsystems/nautilus_trader](https://github.com/nautechsystems/nautilus_trader) — Production-grade Rust-native trading engine with deterministic event-driven architecture `Rust` · ⭐ 33,038 · forks 4,614 · updated 2027-01-01 · license LGPL-3.0
- [nkaz001/hftbacktest](https://github.com/nkaz001/hftbacktest) — Free, open source, a high frequency trading and market making backtesting and trading bot, which accounts for limit orders, queue positions, and latencies, utilizing full tick data for trades and… `Rust` · ⭐ 5,306 · forks 1,008 · updated 2025-12-23 · license MIT
- [rorysroes/SGX-Full-OrderBook-Tick-Data-Trading-Strategy](https://github.com/rorysroes/SGX-Full-OrderBook-Tick-Data-Trading-Strategy) — Providing the solutions for high-frequency trading (HFT) strategies using data science approaches (Machine Learning) on Full Orderbook Tick Data. `Jupyter Notebook` · ⭐ 2,388 · forks 699 · updated 2022-08-27 · no license
- [alpacahq/pylivetrader](https://github.com/alpacahq/pylivetrader) — Python live trade execution library with zipline interface. `Python` · ⭐ 686 · forks 197 · updated 2022-10-04 · license Apache-2.0
- [roq-trading/roq-api](https://github.com/roq-trading/roq-api) — C++ interfaces used to communicate with Roq's market gateways. `C++` · ⭐ 519 · forks 110 · updated 2026-12-10 · license MIT
- [fremantle-industries/tai](https://github.com/fremantle-industries/tai) — A composable, real time, market data and trade execution toolkit. Built with Elixir, runs on the Erlang virtual machine `Elixir` · ⭐ 500 · forks 82 · updated 2024-12-07 · license MIT
- [bradleyboyuyang/ML-HFT](https://github.com/bradleyboyuyang/ML-HFT) — High frequency trading (HFT) framework built for futures using machine learning and deep learning techniques `Jupyter Notebook` · ⭐ 621 · forks 142 · updated 2022-09-20 · no license
- [StratCraftsAI/NexusFix](https://github.com/StratCraftsAI/NexusFix) — A zero-alloc, compile-time hardened FIX engine built for sub-100ns execution. `C++` · ⭐ 110 · forks 18 · updated 2026-07-21 · license MIT
- [alexey-ernest/go-hft-orderbook](https://github.com/alexey-ernest/go-hft-orderbook) — Golang implementation of a Limit Order Book (LOB) for high frequency trading in crypto exchanges `Go` · ⭐ 279 · forks 59 · updated 2023-12-18 · license MIT
- [carlos8f/bot18](https://github.com/carlos8f/bot18) — Bot18 is a high-frequency cryptocurrency trading bot developed by Zenbot creator @carlos8f `HTML` · ⭐ 205 · forks 26 · updated 2022-12-02 · custom license
- [fremantle-industries/workbench](https://github.com/fremantle-industries/workbench) — From Idea to Execution - Manage your trading operation across a distributed cluster `Elixir` · ⭐ 122 · forks 22 · updated 2023-03-06 · license MIT
- [automatedalgo/apex](https://github.com/automatedalgo/apex) — Algorithmic trading strategies research and execution platform `C++` · ⭐ 103 · forks 20 · updated 2026-07-12 · license LGPL-3.0
- [fremantle-industries/prop](https://github.com/fremantle-industries/prop) — An open and opinionated trading platform using productive & familiar open source libraries and tools for strategy research, execution and operation. `Elixir` · ⭐ 57 · forks 12 · updated 2023-03-06 · license MIT
- [FinancialComputingUCL/DRL_for_Active_High_Frequency_Trading](https://github.com/FinancialComputingUCL/DRL_for_Active_High_Frequency_Trading) — We introduce the first end-to-end Deep Reinforcement Learning based framework for active high frequency trading. `Python` · ⭐ 91 · forks 29 · updated 2023-11-23 · license MIT
- [Manudecara/Algo-Trading](https://github.com/Manudecara/Algo-Trading) — This is my github repository where I post trading strategies, tutorials and research on quantitative finance with R, C++ and Python. `R` · ⭐ 153 · forks 39 · updated 2021-09-15 · license MIT
- [paaak/TradeConnector](https://github.com/paaak/TradeConnector) — Cloud-native, algorithmic trade execution platform, harnessing data-driven insights for adaptive, centralized market access Portal. `TypeScript` · ⭐ 24 · forks 0 · updated 2025-10-20 · license MIT
- [ghgr/HFT_Bitcoin](https://github.com/ghgr/HFT_Bitcoin) — Analysis of High Frequency Trading on Bitcoin exchanges `Jupyter Notebook` · ⭐ 174 · forks 46 · updated 2017-08-21 · no license
- [joshuapjacob/almgren-chriss-optimal-execution](https://github.com/joshuapjacob/almgren-chriss-optimal-execution) — An optimal trading trajectory solver. `Jupyter Notebook` · ⭐ 49 · forks 10 · updated 2022-02-02 · license MIT
- [apolanco3225/Deep-Reinforcement-Learning-for-Optimal-Execution-of-Portfolio-Transactions-using-DDPG](https://github.com/apolanco3225/Deep-Reinforcement-Learning-for-Optimal-Execution-of-Portfolio-Transactions-using-DDPG) — Performing a trading strategy using deep deterministic policy gradients to know when to buy, hold or sell stocks in a virtual environment that simulates stock prices. `Jupyter Notebook` · ⭐ 57 · forks 24 · updated 2019-04-08 · no license

### Hardware Acceleration (FPGA & GPU)

- [muditbhargava66/High-Frequency-Trading-FPGA-System](https://github.com/muditbhargava66/High-Frequency-Trading-FPGA-System) — The High-Frequency Trading FPGA System is an ultra-low latency platform for electronic trading on FPGAs. `Verilog` · ⭐ 196 · forks 43 · updated 2024-04-25 · license MIT
- [NVIDIA/accelerated-quant-finance](https://github.com/NVIDIA/accelerated-quant-finance) — Quantitative finance example applications on GPUs using portable programming models. `C++` · ⭐ 111 · forks 25 · updated 2024-06-17 · custom license
- [Kodoh/Orderbook](https://github.com/Kodoh/Orderbook) — Open source High-Frequency Trading Order Book with FPGA Acceleration `Makefile` · ⭐ 88 · forks 19 · updated 2025-01-26 · license MIT
- [Essenceia/Nasdaq-HFT-FPGA](https://github.com/Essenceia/Nasdaq-HFT-FPGA) — RTL design for a nasdaq compatible high frequency trading low level. Supports itch on moldudp64. `C` · ⭐ 122 · forks 28 · updated 2023-12-24 · custom license
- [mustafabbas/ECE1373_2016_hft_on_fpga](https://github.com/mustafabbas/ECE1373_2016_hft_on_fpga) — High Frequency Trading using Vivado HLS `Verilog` · ⭐ 175 · forks 47 · updated 2017-06-08 · license MIT
- [nckubugman/NetFPGA-SUME-High-Frequency-Trading-Machine](https://github.com/nckubugman/NetFPGA-SUME-High-Frequency-Trading-Machine) — Use NetFPGA SUME to implement HFT Machine based on TWSE Stock Server `Verilog` · ⭐ 31 · forks 7 · updated 2018-11-20 · no license

### Brokerage & Exchange APIs (Execution Frameworks)

- [ccxt/ccxt](https://github.com/ccxt/ccxt) — A unified trading API with more than 100 crypto exchanges and prediction markets in JavaScript / TypeScript / Python / C# / PHP / Go / Java / Rust `Python` · ⭐ 45,455 · forks 9,102 · updated 2026-12-31 · license MIT
- [jamesmawm/High-Frequency-Trading-Model-with-IB](https://github.com/jamesmawm/High-Frequency-Trading-Model-with-IB) — A high-frequency trading model using Interactive Brokers API with pairs and mean-reversion in Python `Python` · ⭐ 2,973 · forks 683 · updated 2025-05-29 · license MIT
- [brndnmtthws/thetagang](https://github.com/brndnmtthws/thetagang) — ThetaGang is an IBKR bot for collecting money `Python` · ⭐ 2,787 · forks 387 · updated 2026-12-07 · license AGPL-3.0
- [pmxt-dev/pmxt](https://github.com/pmxt-dev/pmxt) — CCXT for prediction markets. PMXT is a unified API for trading on Polymarket, Kalshi, and more. `TypeScript` · ⭐ 2,256 · forks 288 · updated 2026-09-30 · license MIT
- [alpacahq/alpaca-mcp-server](https://github.com/alpacahq/alpaca-mcp-server) — Alpaca’s official MCP Server lets you trade stocks, ETFs, crypto, and options, run data analysis, and build strategies in plain English directly from your favorite LLM tools and IDEs `Python` · ⭐ 1,249 · forks 404 · updated 2026-11-24 · license MIT
- [rburkholder/trade-frame](https://github.com/rburkholder/trade-frame) — C++ 17 based library (with sample applications) for testing equities, futures, currencies, etfs & options based automated trading ideas using DTN IQFeed real time data feed and Interactive Brokers… `C++` · ⭐ 690 · forks 194 · updated 2026-12-25 · custom license
- [sieblyio/binance](https://github.com/sieblyio/binance) — Node.js & JavaScript SDK for Binance REST APIs & WebSockets, with TypeScript & browser support, integration tests, beautification & more. `TypeScript` · ⭐ 936 · forks 292 · updated 2026-12-28 · license MIT
- [quant-king299/EasyXT](https://github.com/quant-king299/EasyXT) — EasyXT是基于miniqmt中xtquant的二次开发封装库，旨在简化xtquant的使用，提供更友好的API接口。通过统一的接口设计、智能参数处理和完善的错误处理，让量化交易开发变得更加简单高效。 `Python` · ⭐ 764 · forks 226 · updated 2026-12-11 · license MIT
- [nooperpudd/ctpwrapper](https://github.com/nooperpudd/ctpwrapper) — 上海期货交易所CTP接口 Shanghai Future CTP Interface CTP Python API Wrapper `Python` · ⭐ 622 · forks 172 · updated 2026-06-08 · custom license
- [rmbell09-lang/tradesight](https://github.com/rmbell09-lang/tradesight) — Self-hosted Python strategy research and Alpaca paper trading with broker reconciliation, evidence gates, and live execution disabled. `Python` · ⭐ 173 · forks 25 · updated 2026-10-08 · no license
- [sieblyio/bybit-api](https://github.com/sieblyio/bybit-api) — Node.js SDK for the Bybit APIs and WebSockets, with TypeScript & browser support. `TypeScript` · ⭐ 353 · forks 105 · updated 2026-12-28 · license MIT
- [rediar/InteractiveBrokers-Algo-Trading-API](https://github.com/rediar/InteractiveBrokers-Algo-Trading-API) — Java/MySQL real-time algorithmic trading using Interactive Brokers API `Java` · ⭐ 277 · forks 95 · updated 2023-06-12 · license Apache-2.0
- [deepentropy/ibx](https://github.com/deepentropy/ibx) — Direct connection engine for Interactive Brokers in Rust. No Java Gateway required. Ultra-low-latency orders and market data. Rust + Python (PyO3). `Rust` · ⭐ 211 · forks 37 · updated 2026-12-12 · license AGPL-3.0
- [sieblyio/okx-api](https://github.com/sieblyio/okx-api) — Complete JavaScript & Node.js SDK for the OKX APIs and WebSockets, with TypeScript & browser support & integration tests `TypeScript` · ⭐ 170 · forks 51 · updated 2026-12-28 · license MIT
- [sieblyio/bitget-api](https://github.com/sieblyio/bitget-api) — JavaScript & Node.js SDK for the Bitget APIs and WebSockets, with TypeScript & browser support. `TypeScript` · ⭐ 75 · forks 40 · updated 2026-12-28 · license MIT
- [aicheung/0dte-trader](https://github.com/aicheung/0dte-trader) — Trade 0DTE options algorithmically using Interactive Brokers (IBKR) API. `Python` · ⭐ 101 · forks 33 · updated 2023-01-27 · no license
- [ajhpark/ib_nope](https://github.com/ajhpark/ib_nope) — Automated trading system for NOPE strategy over IBKR TWS `Python` · ⭐ 34 · forks 19 · updated 2021-04-22 · license AGPL-3.0
- [romanmichaelpaolucci/Quant_Dev](https://github.com/romanmichaelpaolucci/Quant_Dev) — A solution to critical stages of algorithmic trading system development using Interactive Broker's Java API `N/A` · ⭐ 68 · forks 32 · updated 2020-01-03 · no license

### Utilities

- [goldmansachs/gs-quant](https://github.com/goldmansachs/gs-quant) — Python toolkit for quantitative finance `Python` · ⭐ 15,559 · forks 2,211 · updated 2026-12-30 · license Apache-2.0
- [TA-Lib/ta-lib-python](https://github.com/TA-Lib/ta-lib-python) — Python wrapper for TA-Lib (http://ta-lib.org/). `Cython` · ⭐ 12,599 · forks 2,039 · updated 2026-12-30 · license BSD-2-Clause
- [lballabio/QuantLib](https://github.com/lballabio/QuantLib) — The QuantLib C++ library `C++` · ⭐ 7,997 · forks 2,471 · updated 2026-12-30 · custom license
- [waditu/czsc](https://github.com/waditu/czsc) — 缠中说禅技术分析工具；缠论；股票；期货；Quant；量化交易 `Rust` · ⭐ 6,773 · forks 1,831 · updated 2026-12-26 · custom license
- [google/tf-quant-finance](https://github.com/google/tf-quant-finance) — High-performance TensorFlow library for quantitative finance. `Python` · ⭐ 5,729 · forks 719 · updated 2026-12-21 · license Apache-2.0
- [bukosabino/ta](https://github.com/bukosabino/ta) — Technical Analysis Library using Pandas and Numpy `Jupyter Notebook` · ⭐ 5,307 · forks 1,167 · updated 2026-03-18 · license MIT
- [JerBouma/FinanceToolkit](https://github.com/JerBouma/FinanceToolkit) — Transparent, open-source financial analysis in Python with 1,400+ metrics for ratios, valuation models, risk, performance, technical indicators, options, bonds, econometrics and macroeconomics from… `Python` · ⭐ 5,744 · forks 700 · updated 2027-01-01 · license MIT
- [shashankvemuri/Finance](https://github.com/shashankvemuri/Finance) — Python toolkit for quantitative finance: stock analysis, technical indicators, strategy backtesting, portfolio optimization, and financial modeling. `Python` · ⭐ 4,466 · forks 399 · updated 2026-09-12 · license MIT
- [ta4j/ta4j](https://github.com/ta4j/ta4j) — A Java library for technical analysis. `Java` · ⭐ 2,559 · forks 816 · updated 2026-12-31 · custom license
- [joshyattridge/smart-money-concepts](https://github.com/joshyattridge/smart-money-concepts) — Discover our Python package designed for algorithmic trading. It brings ICT's smart money concepts to Python, offering a range of indicators for your algorithmic trading strategies. `Python` · ⭐ 2,388 · forks 962 · updated 2026-04-03 · license MIT
- [quickfix/quickfix](https://github.com/quickfix/quickfix) — QuickFIX C++ Fix Engine Library `C++` · ⭐ 2,024 · forks 914 · updated 2027-01-01 · custom license
- [pmorissette/ffn](https://github.com/pmorissette/ffn) — ffn - a financial function library for Python `Python` · ⭐ 2,716 · forks 415 · updated 2026-12-31 · license MIT
- [LastAncientOne/Stock_Analysis_For_Quant](https://github.com/LastAncientOne/Stock_Analysis_For_Quant) — Various Types of Stock Analysis in Excel, Matlab, Power BI, Python, R, and Tableau `Jupyter Notebook` · ⭐ 2,105 · forks 515 · updated 2025-05-04 · license MIT
- [TA-Lib/ta-lib](https://github.com/TA-Lib/ta-lib) — Technical analysis library: indicators and candlestick patterns, batch and streaming, native in C, Rust, Java, C#... and more `C` · ⭐ 1,802 · forks 336 · updated 2027-01-01 · license BSD-3-Clause
- [cinar/indicator](https://github.com/cinar/indicator) — High-performance technical analysis indicators and backtesting framework in Go. Zero dependencies. See how! `Go` · ⭐ 1,971 · forks 298 · updated 2026-12-28 · license AGPL-3.0
- [lit26/finvizfinance](https://github.com/lit26/finvizfinance) — Finviz analysis python library. `Python` · ⭐ 1,872 · forks 306 · updated 2026-11-18 · license MIT
- [avhz/RustQuant](https://github.com/avhz/RustQuant) — Rust library for quantitative finance. `Rust` · ⭐ 1,866 · forks 222 · updated 2026-10-04 · license Apache-2.0
- [massive-com/client-python](https://github.com/massive-com/client-python) — The official Python client library for the Massive.com REST and WebSocket API. `Python` · ⭐ 1,524 · forks 362 · updated 2026-12-31 · license MIT
- [LuxAlgo/PineTS](https://github.com/LuxAlgo/PineTS) — Run Pine Script® anywhere. PineTS is LuxAlgo's open-source Pine Script® runtime for Node.js and the browser. `TypeScript` · ⭐ 1,143 · forks 289 · updated 2026-12-23 · license AGPL-3.0
- [tradingtechnologies/Strata](https://github.com/tradingtechnologies/Strata) — Open source analytics and market risk library from OpenGamma `Java` · ⭐ 1,021 · forks 337 · updated 2026-12-22 · license Apache-2.0

## Alpha, Strategies & Microstructure

### Alpha Research

- [hugo2046/QuantsPlaybook](https://github.com/hugo2046/QuantsPlaybook) — 量化研究-券商金工研报复现 `Jupyter Notebook` · ⭐ 7,171 · forks 1,579 · updated 2026-12-21 · custom license
- [quantopian/alphalens](https://github.com/quantopian/alphalens) — Performance analysis of predictive (alpha) stock factors `Jupyter Notebook` · ⭐ 4,554 · forks 1,384 · updated 2024-02-12 · license Apache-2.0
- [QuantaAlpha/QuantaAlpha](https://github.com/QuantaAlpha/QuantaAlpha) — QuantaAlpha transforms how you discover quantitative alpha factors by combining LLM intelligence with evolutionary strategies. `Python` · ⭐ 1,747 · forks 328 · updated 2026-06-29 · no license
- [yli188/WorldQuant_alpha101_code](https://github.com/yli188/WorldQuant_alpha101_code) — Code implementation of the Quantigic 101 Formulaic Alphas `Python` · ⭐ 922 · forks 263 · updated 2019-03-07 · no license
- [Miasyster/QuantGPT](https://github.com/Miasyster/QuantGPT) — Agent-driven alpha factory — LLM autonomously designs, backtests, and submits factors to WorldQuant BRAIN `Python` · ⭐ 545 · forks 142 · updated 2026-11-23 · license MIT
- [cn-vhql/FactorHub](https://github.com/cn-vhql/FactorHub) — FactorHub is an open-source modern quantitative factor analysis platform designed specifically for the Chinese A-share market. `Python` · ⭐ 441 · forks 128 · updated 2026-07-12 · no license
- [DulyHao/AlphaForge](https://github.com/DulyHao/AlphaForge) — Official implementation for AAAI2025: AlphaForge: A Framework to Mine and Dynamically Combine Formulaic Alpha Factors `Python` · ⭐ 455 · forks 108 · updated 2024-09-01 · no license
- [nuglifeleoji/Factor-Research](https://github.com/nuglifeleoji/Factor-Research) — Advanced Quantitative Factor Research: ML-powered stock return prediction with 72% performance improvement. `Jupyter Notebook` · ⭐ 424 · forks 62 · updated 2025-08-22 · no license
- [residual-lab/alpha-harness](https://github.com/residual-lab/alpha-harness) — Alpha Harness is a dedicated workspace designed to simplify quantitative financial research. `Python` · ⭐ 158 · forks 116 · updated 2026-12-23 · license MIT
- [je-suis-tm/machine-learning](https://github.com/je-suis-tm/machine-learning) — Python machine learning applications in image processing, recommender system, matrix completion, netflix problem and algorithm implementations including Co-clustering, Funk SVD, SVD++, Non-negative… `Jupyter Notebook` · ⭐ 265 · forks 56 · updated 2022-12-16 · license Apache-2.0
- [VernonOY/alpha-skills](https://github.com/VernonOY/alpha-skills) — Quantitative factor research skills for AI coding assistants `N/A` · ⭐ 137 · forks 23 · updated 2026-04-14 · license Apache-2.0
- [FinStep-AI/Alpha-R1](https://github.com/FinStep-AI/Alpha-R1) — Alpha Screening with LLM Reasoning via Reinforcement Learning `Python` · ⭐ 114 · forks 21 · updated 2026-09-09 · no license
- [wukan1986/alpha_examples](https://github.com/wukan1986/alpha_examples) — alpha投研示例 `Python` · ⭐ 97 · forks 36 · updated 2026-02-05 · license MIT
- [yupoet/aurumq-rl](https://github.com/yupoet/aurumq-rl) — RL stock selection for China A-share — bundled polars-native factor library (105 Alpha101 + 191 GTJA Alpha191 = 296 factors), board-aware price limits, GPU train + ONNX CPU infer, MIT-licensed. `Python` · ⭐ 58 · forks 15 · updated 2026-07-24 · custom license
- [x35f/alpha2](https://github.com/x35f/alpha2) — pseudocode and algorithms for the paper "Alpha$^2$: Discovering Logical Formulaic Alphas using Deep Reinforcement Learning" `Python` · ⭐ 248 · forks 44 · updated 2024-07-02 · no license
- [Haohao-end/AI-Agent-Alpha-quantitative-trading-strategy](https://github.com/Haohao-end/AI-Agent-Alpha-quantitative-trading-strategy) — AI-Agent Alpha Quant Strategy: A-Share Sentiment Index — Daily 0–100 sentiment score from Tushare market microstructure signals + AI commentary for risk warnings and position management. `Python` · ⭐ 36 · forks 9 · updated 2026-01-06 · no license
- [ram-ki/101_formulaic_alphas](https://github.com/ram-ki/101_formulaic_alphas) — Implemention of 101 formulaic alphas using qstrader `Python` · ⭐ 51 · forks 9 · updated 2022-07-11 · no license
- [Morgansy/Genetic-Alpha](https://github.com/Morgansy/Genetic-Alpha) — A genetic programming algorithm used for generating alpha factors in the multi-factor investment strategy `Python` · ⭐ 76 · forks 21 · updated 2020-12-23 · no license
- [jojo142/QuantPortfolio](https://github.com/jojo142/QuantPortfolio) — My quant portfolio leverages quantitative finance and data-driven insights to optimize investment strategies. `Jupyter Notebook` · ⭐ 44 · forks 13 · updated 2023-08-19 · no license
- [rosie068/BARRA_risk](https://github.com/rosie068/BARRA_risk) — A risk evaluation program that follows BARRA's CNE6 and USE4 risk model to predict the risk and distribution of factors in a portfolio. Created by Rosemary He Sept. 2019, under Zhiqiang Zhang. `Python` · ⭐ 84 · forks 36 · updated 2020-12-11 · no license

### Statistical Arbitrage

- [manu354/cryptocurrency-arbitrage](https://github.com/manu354/cryptocurrency-arbitrage) — A cryptocurrency arbitrage opportunity calculator. Over 800 currencies and 50 markets. `JavaScript` · ⭐ 1,284 · forks 346 · updated 2022-05-15 · license GPL-3.0
- [YichengYang-Ethan/oracle3-prediction-market-agent](https://github.com/YichengYang-Ethan/oracle3-prediction-market-agent) — Oracle3: open-source trading engine and MCP server for prediction markets. `Python` · ⭐ 656 · forks 89 · updated 2026-12-22 · license Apache-2.0
- [shenyichen105/Deep-Reinforcement-Learning-in-Stock-Trading](https://github.com/shenyichen105/Deep-Reinforcement-Learning-in-Stock-Trading) — Using deep actor-critic model to learn best strategies in pair trading `Python` · ⭐ 323 · forks 122 · updated 2017-05-18 · no license
- [SpencerPao/Quantitative_Strategies](https://github.com/SpencerPao/Quantitative_Strategies) — This includes a notebook on how to implement Quantitative Strategies, specifically the Pairs Trading Algorithm. `Jupyter Notebook` · ⭐ 223 · forks 63 · updated 2023-04-19 · no license
- [Krexind/quant-trading](https://github.com/Krexind/quant-trading) — quantitative trading strategies including VIX Calculator, Pattern Recognition, Monte Carlo, Heikin-Ashi, Pair Trading `Python` · ⭐ 47 · forks 7 · updated 2027-01-01 · license MIT
- [marketneutral/pairs-trading-with-ML](https://github.com/marketneutral/pairs-trading-with-ML) — No description provided. `Jupyter Notebook` · ⭐ 219 · forks 71 · updated 2017-09-27 · license Apache-2.0
- [DuarteAbracos/statistical-arbitrage-kalman](https://github.com/DuarteAbracos/statistical-arbitrage-kalman) — Intraday pairs trading engine using Kalman Filters for dynamic beta estimation and Avellaneda-Stoikov optimal execution. `Jupyter Notebook` · ⭐ 29 · forks 8 · updated 2026-04-02 · no license
- [notaconduit/Statistical-Arbitrage-in-Cryptocurrencies](https://github.com/notaconduit/Statistical-Arbitrage-in-Cryptocurrencies) — The goal of this project is to develop a statistical arbitrage strategy for cryptocurrencies using Python `Python` · ⭐ 27 · forks 9 · updated 2024-08-25 · license MIT
- [kanupriyaanand/Pairs_Trading_Quant](https://github.com/kanupriyaanand/Pairs_Trading_Quant) — A pairs trade is a market neutral trading strategy enabling traders to profit from virtually any market conditions. `Python` · ⭐ 23 · forks 5 · updated 2021-11-21 · license MIT
- [sapphire921/HFT-Pairs-Trading](https://github.com/sapphire921/HFT-Pairs-Trading) — High Frequency Pairs Trading Based on Statistical Arbitrage (Python) `Jupyter Notebook` · ⭐ 107 · forks 28 · updated 2019-02-27 · no license
- [kkanagal/MSE448Project](https://github.com/kkanagal/MSE448Project) — Market Making / Stat Arb strategy `Jupyter Notebook` · ⭐ 63 · forks 29 · updated 2017-06-06 · no license

### Event-Driven Trading

- [banbox/banbot](https://github.com/banbox/banbot) — a high-performance, easy-to-use, multi-symbol, multi-strategy, multi-period, multi-account event-driven trading bot `Go` · ⭐ 690 · forks 140 · updated 2026-12-29 · license AGPL-3.0
- [gvolpe/trading](https://github.com/gvolpe/trading) — Trading application written in Scala 3 that showcases an Event-Driven Architecture (EDA) and Functional Programming (FP) `Scala` · ⭐ 667 · forks 77 · updated 2026-12-20 · license Apache-2.0
- [josephchenhk/qtrader](https://github.com/josephchenhk/qtrader) — A Light Event-Driven Algorithmic Trading Engine `Python` · ⭐ 549 · forks 108 · updated 2026-12-17 · no license
- [featherenvy/botvana](https://github.com/featherenvy/botvana) — Botvana is high-performance and event-driven trading system built using Rust (in early development). `Rust` · ⭐ 249 · forks 48 · updated 2022-05-12 · license AGPL-3.0
- [ProgramComputer/earnings-trade-automation](https://github.com/ProgramComputer/earnings-trade-automation) — Automated Python trading bot for earnings calendar spread options with Kelly Criterion, Alpaca API integration, and Google Sheets tracking. `Python` · ⭐ 24 · forks 12 · updated 2026-12-31 · license ISC
- [Zhihan1996/TradeTheEvent](https://github.com/Zhihan1996/TradeTheEvent) — [ACL 2021-Findings] Implementation of "Trade the Event: Corporate Events Detection for News-Based Event-Driven Trading." `Python` · ⭐ 129 · forks 26 · updated 2021-09-11 · no license
- [Ben-Sherman/quarterly-earnings-machine-learning-algo](https://github.com/Ben-Sherman/quarterly-earnings-machine-learning-algo) — A Commission-Free Algo Trading Bot By Machine Learning Company SEC Filing Language `Python` · ⭐ 42 · forks 19 · updated 2020-12-27 · no license

### Market Making & Liquidity Provision

- [hummingbot/hummingbot](https://github.com/hummingbot/hummingbot) — Open source software that helps you create and deploy high-frequency crypto trading bots `Python` · ⭐ 21,946 · forks 5,256 · updated 2026-12-30 · license Apache-2.0
- [fedecaccia/avellaneda-stoikov](https://github.com/fedecaccia/avellaneda-stoikov) — Avellaneda-Stoikov HFT market making algorithm implementation `Python` · ⭐ 745 · forks 179 · updated 2023-07-06 · no license
- [godzilla-foundation/godzilla-community](https://github.com/godzilla-foundation/godzilla-community) — godzilla.dev is an open-source C++/Python infrastructure for self-hosted crypto funding rate arbitrage and market making, with ultra low-latency and enterprise private deployment `C++` · ⭐ 403 · forks 69 · updated 2026-12-11 · license Apache-2.0
- [purefinance/mmb](https://github.com/purefinance/mmb) — Trading bot implemented in Rust, with market making and strategy automation for any exchange or blockchain. `Rust` · ⭐ 616 · forks 101 · updated 2022-11-17 · license GPL-3.0
- [rodlaf/KalshiMarketMaker](https://github.com/rodlaf/KalshiMarketMaker) — Deploy simple market making strategies on Kalshi `Python` · ⭐ 479 · forks 84 · updated 2026-04-14 · license MIT
- [kachence/polymm](https://github.com/kachence/polymm) — A Polymarket sports market-making / arbitrage bot in Python - de-vig sportsbook odds, quote, hedge. The retired code behind a public $5k wallet. `Python` · ⭐ 132 · forks 41 · updated 2026-08-16 · license MIT
- [javifalces/HFTFramework](https://github.com/javifalces/HFTFramework) — HFTFramework utilized for research on " A reinforcement learning approach to improve the performance of the Avellaneda-Stoikov market-making algorithm " `Jupyter Notebook` · ⭐ 312 · forks 64 · updated 2026-12-31 · license Apache-2.0
- [DipperPol/quant-formulas-trading](https://github.com/DipperPol/quant-formulas-trading) — Quant formulas for trading, plug into Claude Code, Grok & any AI: Kelly, Black-Scholes, Avellaneda-Stoikov, Almgren-Chriss, Deflated Sharpe, risk parity. 49 functions, 42 tests, 1-command install. `Python` · ⭐ 218 · forks 51 · updated 2026-12-10 · license MIT
- [holypolyfoundation/bs-p](https://github.com/holypolyfoundation/bs-p) — Ultra-low latency AVX-512 Polymarket market-making kernel (Logit Jump-Diffusion + Avellaneda-Stoikov in logit space) `C` · ⭐ 166 · forks 38 · updated 2026-07-04 · license MIT
- [Polytutor-AI-Labs/polymarket-trading-bot-strategy](https://github.com/Polytutor-AI-Labs/polymarket-trading-bot-strategy) — PolyTutor overview of Polymarket trading bots: strategy guides (copy trading, market making, dump-hedge, last-seconds, sports), case studies, and engineering notes. Smart trading. Real edge. `N/A` · ⭐ 214 · forks 2 · updated 2026-10-15 · no license
- [KodAgge/Reinforcement-Learning-for-Market-Making](https://github.com/KodAgge/Reinforcement-Learning-for-Market-Making) — Using tabular and deep reinforcement learning methods to infer optimal market making strategies `Jupyter Notebook` · ⭐ 263 · forks 57 · updated 2023-06-29 · no license
- [octavi42/prediction-market-maker](https://github.com/octavi42/prediction-market-maker) — Market-making strategy that placed #2 in Paradigm's Prediction Market Challenge. 110 iterations, 8 hours. `Python` · ⭐ 37 · forks 6 · updated 2026-04-10 · license MIT
- [JJJerome/mbt_gym](https://github.com/JJJerome/mbt_gym) — mbt_gym is a module which provides a suite of gym environments for training reinforcement learning (RL) agents to solve model-based high-frequency trading problems such as market-making and optimal… `HTML` · ⭐ 192 · forks 56 · updated 2024-01-08 · license BSD-3-Clause
- [0xbrutusdev/polymarket-5min-crypto-trading-bot](https://github.com/0xbrutusdev/polymarket-5min-crypto-trading-bot) — An automated market making bot for the Polymarket Prediction Market: https://polymarket.com/@ed2kafegikjg5l \| polymarket bot polymarket bot polymarket bot polymarket bot polymarket bot polymarket… `Python` · ⭐ 72 · forks 24 · updated 2026-12-18 · no license
- [mmssss/hft-market-making](https://github.com/mmssss/hft-market-making) — Implementation of HFT backtesting simulator and Stoikov strategy `Jupyter Notebook` · ⭐ 153 · forks 40 · updated 2023-05-06 · no license
- [tradeparadex/QuantZone](https://github.com/tradeparadex/QuantZone) — Market Making Strategy for Paradex Perpetuals `Python` · ⭐ 52 · forks 23 · updated 2025-12-22 · no license
- [Drakkar-Software/OctoBot-Market-Making](https://github.com/Drakkar-Software/OctoBot-Market-Making) — Crypto market making strategy automation software for MEXC, Bitmart, Binance and 15+ exchanges based on OctoBot and available as an open source trading bot. `Python` · ⭐ 45 · forks 13 · updated 2026-03-30 · license GPL-3.0
- [keanekwa/Optiver-Ready-Trader-Go](https://github.com/keanekwa/Optiver-Ready-Trader-Go) — Implemented the Avellaneda-Stoikov market-making strategy in an automated trading algorithm. Completed as part of the Optiver Ready Trader Go competition. `Python` · ⭐ 110 · forks 29 · updated 2023-05-19 · license GPL-3.0
- [mdibo/Avellaneda-Stoikov](https://github.com/mdibo/Avellaneda-Stoikov) — Python code for High-frequency trading in a limit order book by Marco Avellaneda and Sasha Stoikov `Python` · ⭐ 153 · forks 79 · updated 2020-05-09 · no license
- [ESkripichnikov/market-making](https://github.com/ESkripichnikov/market-making) — Reinforcement Learning in Market Making is a project that explores the application of RL techniques to develop market-making strategies, comparing them with baseline approaches and conducting… `Jupyter Notebook` · ⭐ 45 · forks 9 · updated 2023-06-14 · no license

### Factor Investing & Smart Beta

- [shokru/mlfactor.github.io](https://github.com/shokru/mlfactor.github.io) — Website dedicated to a book on machine learning for factor investing `HTML` · ⭐ 263 · forks 126 · updated 2023-07-17 · no license
- [ArturSepp/factorlasso](https://github.com/ArturSepp/factorlasso) — Sparse multi-output factor-model estimation with sign constraints, prior-centered shrinkage, data-driven grouped penalties, and consistent factor covariance assembly `Python` · ⭐ 29 · forks 8 · updated 2027-01-01 · license MIT
- [husainm97/quant-lab-alpha](https://github.com/husainm97/quant-lab-alpha) — Open-source investment analytics platform bridging academic research and retail finance. `Python` · ⭐ 42 · forks 8 · updated 2026-05-17 · license MIT
- [xinyue6688/Barra-CNE5](https://github.com/xinyue6688/Barra-CNE5) — Replicate Barra CNE5 multi-factor model and conduct portfolio risk analysis `Python` · ⭐ 25 · forks 7 · updated 2025-06-17 · no license
- [JL-ghcoder/Everything-About-Factor-Investing](https://github.com/JL-ghcoder/Everything-About-Factor-Investing) — 与因子投资有关的理论与模型 `Jupyter Notebook` · ⭐ 29 · forks 3 · updated 2024-10-28 · license MIT
- [PierreNowi/cs230-project](https://github.com/PierreNowi/cs230-project) — Deep Reinforcement Learning Framework for Factor Investing `Jupyter Notebook` · ⭐ 32 · forks 13 · updated 2023-03-25 · license MIT
- [viniesposito/py-mlfactor](https://github.com/viniesposito/py-mlfactor) — Rewriting the code in "Machine Learning for Factor Investing" in Python `Jupyter Notebook` · ⭐ 100 · forks 31 · updated 2021-02-09 · no license
- [prmkowalski/filib](https://github.com/prmkowalski/filib) — Factor Investing Library `Python` · ⭐ 30 · forks 3 · updated 2022-11-12 · license Apache-2.0
- [dppalomar/covFactorModel](https://github.com/dppalomar/covFactorModel) — Covariance Matrix Estimation via Factor Models `R` · ⭐ 38 · forks 13 · updated 2019-03-25 · license GPL-3.0
- [sanjeevai/multi-factor-model](https://github.com/sanjeevai/multi-factor-model) — Build a statistical risk model using PCA. Optimize the portfolio using the risk model and factors using multiple optimization formulations. `Jupyter Notebook` · ⭐ 135 · forks 35 · updated 2018-12-31 · no license
- [sanjeevai/smart-beta-portfolio-optimization](https://github.com/sanjeevai/smart-beta-portfolio-optimization) — Built a smart beta portfolio and compared it to a benchmark index by calculating the tracking error. Built a portfolio using quadratic programming to optimize the weights.. `HTML` · ⭐ 69 · forks 28 · updated 2019-02-07 · no license

### Market Microstructure

- [visualHFT/VisualHFT](https://github.com/visualHFT/VisualHFT) — VisualHFT Terminal: open-source observability and decision terminal for electronic trading desks. Live Level 2 order books, microstructure analytics, and quantitative execution monitoring. `C#` · ⭐ 1,244 · forks 257 · updated 2026-12-05 · license Apache-2.0
- [suislanchez/polymarket-kalshi-weather-bot](https://github.com/suislanchez/polymarket-kalshi-weather-bot) — Multi-platform prediction market trading bot: trades weather temperature markets on Kalshi (KXHIGH series) and Polymarket using 31-member GFS ensemble forecasts + BTC 5-min microstructure signals. `Python` · ⭐ 897 · forks 217 · updated 2026-03-02 · no license
- [alpacahq/example-hftish](https://github.com/alpacahq/example-hftish) — Example Order Book Imbalance Algorithm `Python` · ⭐ 879 · forks 247 · updated 2023-07-25 · no license
- [sadighian/crypto-rl](https://github.com/sadighian/crypto-rl) — Deep Reinforcement Learning toolkit: record and replay cryptocurrency limit order book data & train a DDQN agent `Python` · ⭐ 966 · forks 237 · updated 2022-01-12 · no license
- [joaquinbejar/OrderBook-rs](https://github.com/joaquinbejar/OrderBook-rs) — A high-performance, thread-safe limit order book implementation written in Rust. `Rust` · ⭐ 575 · forks 104 · updated 2026-12-22 · license MIT
- [DrAshBooth/PyLOB](https://github.com/DrAshBooth/PyLOB) — Fully functioning fast Limit Order Book written in Python `Python` · ⭐ 203 · forks 64 · updated 2026-08-14 · custom license
- [FinancialComputingUCL/LOBFrame](https://github.com/FinancialComputingUCL/LOBFrame) — LOBFrame is a novel, open-source code base which presents a renewed way to process large-scale Limit Order Book (LOB) data. `Python` · ⭐ 276 · forks 58 · updated 2026-11-17 · no license
- [Synpath-ai/synpath](https://github.com/Synpath-ai/synpath) — One open-source API for prediction markets. Trade Kalshi, Polymarket, Polymarket US and Opinion with one Python SDK: unified market data, smart order routing across venues, and advanced order types. `Python` · ⭐ 242 · forks 23 · updated 2026-11-30 · license MIT
- [cuemacro/tcapy](https://github.com/cuemacro/tcapy) — Open source TCA (transaction cost analysis) Python library for FX spot `Python` · ⭐ 255 · forks 74 · updated 2024-02-02 · license Apache-2.0
- [LeonardoBerti00/TLOB](https://github.com/LeonardoBerti00/TLOB) — This is the official repository for the paper TLOB: A Novel Transformer Model with Dual Attention for Price Trend Prediction with Limit Order Book Data. `Python` · ⭐ 191 · forks 51 · updated 2026-02-24 · license MIT
- [phil8192/ob-analytics](https://github.com/phil8192/ob-analytics) — R package intended for visualisation, analysis and reconstruction of limit order book data `R` · ⭐ 163 · forks 42 · updated 2026-08-21 · custom license
- [intrepidkarthi/orderbook](https://github.com/intrepidkarthi/orderbook) — A fast, embeddable limit-order-book & matching engine in Go — plus a microstructure research harness and a WASM-powered animated explainer. MIT. `Go` · ⭐ 33 · forks 11 · updated 2027-01-01 · license MIT
- [twowaymind/orderflow-metrics](https://github.com/twowaymind/orderflow-metrics) — Microstructure order-flow metrics — Order Flow Imbalance (OFI), depth and trade imbalance. Dependency-free TypeScript. `TypeScript` · ⭐ 20 · forks 4 · updated 2026-09-23 · license MIT
- [yudai-il/High-Frequency](https://github.com/yudai-il/High-Frequency) — High Frequency Analysis Based On Level-2 Data（Limit Order Book& Transaction Data) `Python` · ⭐ 126 · forks 48 · updated 2024-05-20 · no license
- [mansoor-mamnoon/limit-order-book](https://github.com/mansoor-mamnoon/limit-order-book) — High-performance limit order book engine with C++ core and Python SDK. Processes 20M+ msgs/sec with µs latency. `C++` · ⭐ 96 · forks 28 · updated 2025-08-30 · no license
- [TexasCoding/project-x-py](https://github.com/TexasCoding/project-x-py) — A high-performance Python SDK for the ProjectX Trading Platform Gateway API. `Python` · ⭐ 35 · forks 18 · updated 2026-12-29 · license MIT
- [matteoprata/LOBCAST](https://github.com/matteoprata/LOBCAST) — LOBCAST is a Python-based open-source framework for stock market trend forecasting using Limit Order Book (LOB) data. `Python` · ⭐ 127 · forks 35 · updated 2024-05-09 · no license
- [ThePredictiveDev/Automated-Financial-Market-Trading-System](https://github.com/ThePredictiveDev/Automated-Financial-Market-Trading-System) — This project is a Python-based trading simulator that allows users to simulate trading strategies, manage an order book, and interact with a mock trading environment using various algorithmic traders. `Python` · ⭐ 43 · forks 13 · updated 2026-08-14 · license MIT
- [AsthaMishra/matching-engine](https://github.com/AsthaMishra/matching-engine) — From-scratch limit order book + matching engine in Rust. ~100 ns book ops replaying 104M operations from real NASDAQ ITCH 5.0 data; 143-fill sweeps in 2 µs. `Rust` · ⭐ 50 · forks 7 · updated 2026-08-14 · no license
- [peernagy/lob_bench](https://github.com/peernagy/lob_bench) — Benchmarking library for generative models of Limit Order Book data (LOBSTER) `Jupyter Notebook` · ⭐ 55 · forks 13 · updated 2026-01-27 · no license
- [SocrAItes/Market-Impact-Radar](https://github.com/SocrAItes/Market-Impact-Radar) — 可自部署的金融新闻监测与市场影响评分系统：严格防未来函数（Point-in-Time）快照归档、在线学习门禁、事件聚类、中文传导摘要与企业微信推送 `Python` · ⭐ 20 · forks 0 · updated 2026-12-06 · license MIT
- [ozankenangungor/orderbook-replay-lab](https://github.com/ozankenangungor/orderbook-replay-lab) — Low-latency Limit Order Book research and deterministic replay engine. `Rust` · ⭐ 42 · forks 1 · updated 2026-04-29 · license MIT
- [philippdubach/polymarket-microstructure](https://github.com/philippdubach/polymarket-microstructure) — Replication package for 'The Anatomy of a Decentralized Prediction Market: Microstructure Evidence from the Polymarket Order Book.' Eight stylized facts on a pre-registered 600-market panel plus a… `Python` · ⭐ 28 · forks 3 · updated 2026-05-14 · license MIT

## Modern AI & Foundation Models

### Machine Learning for Trading

- [microsoft/qlib](https://github.com/microsoft/qlib) — Qlib is an AI-oriented Quant investment platform that aims to use AI tech to empower Quant Research, from exploring ideas to implementing productions. `Python` · ⭐ 51,805 · forks 8,190 · updated 2026-12-09 · license MIT
- [hudson-and-thames/mlfinlab](https://github.com/hudson-and-thames/mlfinlab) — MlFinLab helps portfolio managers and traders who want to leverage the power of machine learning by providing reproducible, interpretable, and easy to use tools. `Python` · ⭐ 4,996 · forks 1,287 · updated 2023-10-02 · custom license
- [edtechre/pybroker](https://github.com/edtechre/pybroker) — Algorithmic Trading in Python with Machine Learning `Python` · ⭐ 3,762 · forks 483 · updated 2026-12-30 · custom license
- [mfrdixon/ML_Finance_Codes](https://github.com/mfrdixon/ML_Finance_Codes) — Machine Learning in Finance: From Theory to Practice Book `Jupyter Notebook` · ⭐ 2,735 · forks 651 · updated 2020-06-13 · no license
- [BlackArbsCEO/Adv_Fin_ML_Exercises](https://github.com/BlackArbsCEO/Adv_Fin_ML_Exercises) — Experimental solutions to selected exercises from the book [Advances in Financial Machine Learning by Marcos Lopez De Prado] `Jupyter Notebook` · ⭐ 1,996 · forks 648 · updated 2022-12-08 · license MIT
- [achillesrasquinha/bulbea](https://github.com/achillesrasquinha/bulbea) — Deep Learning based Python Library for Stock Market Prediction and Modelling `Python` · ⭐ 2,355 · forks 486 · updated 2021-01-17 · custom license
- [PacktPublishing/Hands-On-Machine-Learning-for-Algorithmic-Trading](https://github.com/PacktPublishing/Hands-On-Machine-Learning-for-Algorithmic-Trading) — Hands-On Machine Learning for Algorithmic Trading, published by Packt `Jupyter Notebook` · ⭐ 1,970 · forks 695 · updated 2023-01-18 · license MIT
- [robertmartin8/MachineLearningStocks](https://github.com/robertmartin8/MachineLearningStocks) — Using python and scikit-learn to make stock predictions `Python` · ⭐ 1,975 · forks 537 · updated 2024-06-17 · license MIT
- [asavinov/intelligent-trading-bot](https://github.com/asavinov/intelligent-trading-bot) — Intelligent Trading Bot: Automatically generating signals and trading based on machine learning and feature engineering `Python` · ⭐ 1,929 · forks 415 · updated 2026-12-06 · license MIT
- [Rachnog/Deep-Trading](https://github.com/Rachnog/Deep-Trading) — Algorithmic trading with deep learning experiments `OpenEdge ABL` · ⭐ 1,466 · forks 682 · updated 2018-08-07 · no license
- [LastAncientOne/Deep_Learning_Machine_Learning_Stock](https://github.com/LastAncientOne/Deep_Learning_Machine_Learning_Stock) — Deep Learning and Machine Learning stocks represent promising opportunities for both long-term and short-term investors and traders. `Jupyter Notebook` · ⭐ 1,801 · forks 366 · updated 2024-03-01 · license MIT
- [ScottfreeLLC/AlphaPy](https://github.com/ScottfreeLLC/AlphaPy) — Python AutoML for Trading Systems and Sports Betting `Python` · ⭐ 1,797 · forks 283 · updated 2026-10-05 · license Apache-2.0
- [emoen/Machine-Learning-for-Asset-Managers](https://github.com/emoen/Machine-Learning-for-Asset-Managers) — Implementation of code snippets, exercises and application to live data from Machine Learning for Asset Managers (Elements in Quantitative Finance) written by Prof. Marcos López de Prado. `Python` · ⭐ 685 · forks 205 · updated 2026-02-11 · license Apache-2.0
- [boyboi86/AFML](https://github.com/boyboi86/AFML) — All the answers for exercises from Advances in Financial Machine Learning by Dr Marco Lopez de Parodo. `Jupyter Notebook` · ⭐ 890 · forks 207 · updated 2024-09-05 · license BSD-3-Clause
- [NourozR/Stock-Price-Prediction-LSTM](https://github.com/NourozR/Stock-Price-Prediction-LSTM) — OHLC Average Prediction of Apple Inc. Using LSTM Recurrent Neural Network `Python` · ⭐ 616 · forks 212 · updated 2023-03-30 · no license
- [jacopotagliabue/MLSys-NYU-2022](https://github.com/jacopotagliabue/MLSys-NYU-2022) — Slides, scripts and materials for the Machine Learning in Finance Course at NYU Tandon, 2022 `Jupyter Notebook` · ⭐ 556 · forks 64 · updated 2022-12-11 · license MIT
- [zcakhaa/Deep-Learning-in-Quantitative-Trading](https://github.com/zcakhaa/Deep-Learning-in-Quantitative-Trading) — This code is for the book `Jupyter Notebook` · ⭐ 470 · forks 124 · updated 2025-03-13 · license MIT
- [stefanoviana/deepalpha](https://github.com/stefanoviana/deepalpha) — AI crypto trading bot with deep neural network (84.9% accuracy, 25 coins). BiLSTM + Attention trained on GPU. Bybit, Binance, OKX, Gate.io. Free cloud or self-hosted. `Python` · ⭐ 60 · forks 19 · updated 2026-05-12 · license MIT
- [kieranjwood/slow-momentum-fast-reversion](https://github.com/kieranjwood/slow-momentum-fast-reversion) — This code accompanies the the paper Slow Momentum with Fast Reversion: A Trading Strategy Using Deep Learning and Changepoint Detection (https://arxiv.org/pdf/2105.13727.pdf). `Python` · ⭐ 283 · forks 111 · updated 2026-03-19 · license MIT
- [mgroncki/IPythonScripts](https://github.com/mgroncki/IPythonScripts) — Tutorials about Quantitative Finance in Python and QuantLib: Pricing, xVAs, Hedging, Portfolio Optimisation, Machine Learning and Deep Learning `Jupyter Notebook` · ⭐ 182 · forks 71 · updated 2026-02-28 · license BSD-3-Clause

### Reinforcement Learning for Trading

- [AI4Finance-Foundation/FinRL](https://github.com/AI4Finance-Foundation/FinRL) — FinRL®: Financial Reinforcement Learning. `Jupyter Notebook` · ⭐ 17,439 · forks 3,713 · updated 2027-01-01 · license MIT
- [tensortrade-org/tensortrade](https://github.com/tensortrade-org/tensortrade) — An open source reinforcement learning framework for training, evaluating, and deploying robust trading agents. `Python` · ⭐ 7,379 · forks 1,352 · updated 2026-02-19 · license Apache-2.0
- [AI4Finance-Foundation/FinRL-Trading](https://github.com/AI4Finance-Foundation/FinRL-Trading) — FinRL-X: An AI-Native Modular Infrastructure for Quantitative Trading `Python` · ⭐ 4,063 · forks 1,168 · updated 2026-12-31 · license Apache-2.0
- [TradeMaster-NTU/TradeMaster](https://github.com/TradeMaster-NTU/TradeMaster) — TradeMaster is an open-source platform for quantitative trading empowered by reinforcement learning `Jupyter Notebook` · ⭐ 3,167 · forks 570 · updated 2025-06-04 · license Apache-2.0
- [ZhengyaoJiang/PGPortfolio](https://github.com/ZhengyaoJiang/PGPortfolio) — PGPortfolio: Policy Gradient Portfolio, the source code of "A Deep Reinforcement Learning Framework for the Financial Portfolio Management Problem"(https://arxiv.org/pdf/1706.10059.pdf). `Python` · ⭐ 1,856 · forks 751 · updated 2021-10-09 · license GPL-3.0
- [AI4Finance-Foundation/FinRL-Meta](https://github.com/AI4Finance-Foundation/FinRL-Meta) — FinRL­®-Meta: Dynamic datasets and market environments for FinRL. `Python` · ⭐ 1,980 · forks 757 · updated 2026-12-31 · license MIT
- [notadamking/RLTrader](https://github.com/notadamking/RLTrader) — A cryptocurrency trading environment using deep reinforcement learning and OpenAI's gym `Python` · ⭐ 1,866 · forks 538 · updated 2022-01-22 · license GPL-3.0
- [ICT-FinD-Lab/alphagen](https://github.com/ICT-FinD-Lab/alphagen) — Generating sets of formulaic alpha (predictive) stock factors via reinforcement learning. `Python` · ⭐ 1,329 · forks 348 · updated 2026-06-04 · no license
- [pskrunner14/trading-bot](https://github.com/pskrunner14/trading-bot) — Stock Trading Bot using Deep Q-Learning `Jupyter Notebook` · ⭐ 1,202 · forks 352 · updated 2023-12-03 · license MIT
- [AI4Finance-Foundation/FinRL-Tutorials](https://github.com/AI4Finance-Foundation/FinRL-Tutorials) — FinRL® Tutorials. Please star. `Jupyter Notebook` · ⭐ 1,242 · forks 437 · updated 2025-03-28 · license MIT
- [samre12/deep-trading-agent](https://github.com/samre12/deep-trading-agent) — Deep Reinforcement Learning based Trading Agent for Bitcoin `Python` · ⭐ 799 · forks 202 · updated 2018-06-07 · license MIT
- [Albert-Z-Guo/Deep-Reinforcement-Stock-Trading](https://github.com/Albert-Z-Guo/Deep-Reinforcement-Stock-Trading) — A light-weight deep reinforcement learning framework for portfolio management. `Jupyter Notebook` · ⭐ 686 · forks 156 · updated 2024-11-06 · license GPL-3.0
- [pythonlessons/RL-Bitcoin-trading-bot](https://github.com/pythonlessons/RL-Bitcoin-trading-bot) — Trying to create Reinforcement Learning powered Bitcoin trading bot `Python` · ⭐ 421 · forks 191 · updated 2025-06-04 · license MIT
- [AI4Finance-Foundation/FinRL_Podracer](https://github.com/AI4Finance-Foundation/FinRL_Podracer) — Cloud-native Financial Reinforcement Learning `Python` · ⭐ 506 · forks 122 · updated 2024-03-15 · custom license
- [yuriak/RLQuant](https://github.com/yuriak/RLQuant) — Applying Reinforcement Learning in Quantitative Trading `Jupyter Notebook` · ⭐ 361 · forks 103 · updated 2024-02-14 · no license
- [TorchTrade/torchtrade](https://github.com/TorchTrade/torchtrade) — Modular reinforcement learning framework for algorithmic trading `Python` · ⭐ 433 · forks 56 · updated 2026-12-08 · license MIT
- [evgps/a3c_trading](https://github.com/evgps/a3c_trading) — Trading with recurrent actor-critic reinforcement learning `Jupyter Notebook` · ⭐ 436 · forks 127 · updated 2023-01-24 · no license
- [benstaf/FinRL_DeepSeek](https://github.com/benstaf/FinRL_DeepSeek) — Code for the paper "FinRL-DeepSeek: LLM-Infused Risk-Sensitive Reinforcement Learning for Trading Agents" arXiv:2502.07393 `Jupyter Notebook` · ⭐ 333 · forks 115 · updated 2025-04-08 · license MIT
- [sunnyswag/StockRL](https://github.com/sunnyswag/StockRL) — 在A股(股票)市场上训练强化学习交易智能体 `Jupyter Notebook` · ⭐ 365 · forks 113 · updated 2024-03-27 · license GPL-3.0
- [LiamConnell/deep-algotrading](https://github.com/LiamConnell/deep-algotrading) — A resource for learning about deep learning techniques from regression to LSTM and Reinforcement Learning using financial data and the fitness functions of algorithmic trading `Jupyter Notebook` · ⭐ 247 · forks 76 · updated 2024-06-10 · license MIT

### Financial NLP (Traditional)

- [ProsusAI/finBERT](https://github.com/ProsusAI/finBERT) — Financial Sentiment Analysis with BERT `Jupyter Notebook` · ⭐ 2,343 · forks 556 · updated 2026-10-12 · license Apache-2.0
- [MengLingchao/Chinese_financial_sentiment_dictionary](https://github.com/MengLingchao/Chinese_financial_sentiment_dictionary) — A Chinese financial sentiment word dictionary `N/A` · ⭐ 225 · forks 47 · updated 2021-08-21 · no license
- [vrunm/Text-Classification-Financial-Phrase-Bank](https://github.com/vrunm/Text-Classification-Financial-Phrase-Bank) — Built a sentiment analysis model to predict the sentiment of a Financial News article. A comparative study of different optimizers used for training was done. `Python` · ⭐ 33 · forks 4 · updated 2026-06-04 · license MIT
- [xwww333/Machine_Learning_NLP_Sentiment_Analysis](https://github.com/xwww333/Machine_Learning_NLP_Sentiment_Analysis) — A machine learning app that analyzes the sentiment of financial analyst reports and detects potential bias in tone. `Jupyter Notebook` · ⭐ 28 · forks 14 · updated 2025-10-03 · no license
- [asupraja3/nlp-finance-forecast](https://github.com/asupraja3/nlp-finance-forecast) — An End-to-End Machine Learning Pipeline that combines financial news sentiment analysis with historical stock price features to predict short-term market movements. `Python` · ⭐ 22 · forks 1 · updated 2025-11-03 · no license
- [dwallach1/Stocker](https://github.com/dwallach1/Stocker) — Financial Web Scraper & Sentiment Classifier `Python` · ⭐ 156 · forks 37 · updated 2020-10-02 · no license

### LLM / AI Agents for Finance

- [TauricResearch/TradingAgents](https://github.com/TauricResearch/TradingAgents) — TradingAgents: Towards Agentic Finance Research `TypeScript` · ⭐ 128,140 · forks 24,352 · updated 2026-12-29 · license Apache-2.0
- [virattt/ai-hedge-fund](https://github.com/virattt/ai-hedge-fund) — An AI Hedge Fund Team `Python` · ⭐ 65,374 · forks 11,456 · updated 2026-12-08 · license MIT
- [shiyu-coder/Kronos](https://github.com/shiyu-coder/Kronos) — Kronos: A Foundation Model for the Language of Financial Markets `Python` · ⭐ 50,835 · forks 8,342 · updated 2026-04-13 · license MIT
- [HKUDS/Vibe-Trading](https://github.com/HKUDS/Vibe-Trading) — "Vibe-Trading: Your Personal Trading Agent" `Python` · ⭐ 45,105 · forks 7,022 · updated 2027-01-01 · license MIT
- [virattt/dexter](https://github.com/virattt/dexter) — An autonomous agent for deep financial research `TypeScript` · ⭐ 28,122 · forks 3,466 · updated 2026-09-23 · no license
- [HKUDS/AI-Trader](https://github.com/HKUDS/AI-Trader) — AI-Trader: From Trading Agents to Financial Intelligence. Build autonomous trading agents. Explore collective intelligence. Verify financial reasoning. `JavaScript` · ⭐ 23,899 · forks 3,579 · updated 2026-12-31 · license MIT
- [AI4Finance-Foundation/FinGPT](https://github.com/AI4Finance-Foundation/FinGPT) — FinGPT: Open-Source Financial Large Language Models! Revolutionize We release the trained model on HuggingFace. `Jupyter Notebook` · ⭐ 21,893 · forks 3,096 · updated 2026-12-31 · license MIT
- [UFund-Me/Qbot](https://github.com/UFund-Me/Qbot) — [updating ...] AI 自动量化交易机器人(完全本地部署) AI-powered Quantitative Investment Research Platform. online docs: https://ufund-me.github.io/Qbot qbot-mini: https://github.com/Charmve/iQuant `Jupyter Notebook` · ⭐ 18,976 · forks 2,640 · updated 2026-03-11 · license MIT
- [xbtlin/ai-berkshire](https://github.com/xbtlin/ai-berkshire) — AI 时代的伯克希尔：支持 Claude Code / Codex / WorkBuddy 的价值投资研究框架。巴菲特·芒格·段永平·李录四大师方法论 + 多Agent并行研究。 \| AI-era Berkshire: a value investing research framework for Claude Code / Codex / WorkBuddy. `HTML` · ⭐ 17,612 · forks 2,529 · updated 2026-12-31 · license MIT
- [OpenByteInc/QuantDinger](https://github.com/OpenByteInc/QuantDinger) — The most complete open-source, self-hosted Agentic Trading OS—AI research, Python strategies, factor discovery, backtesting, optimization, paper/live multi-asset execution, risk controls, monitoring… `Python` · ⭐ 14,782 · forks 2,996 · updated 2027-01-01 · license Apache-2.0
- [microsoft/RD-Agent](https://github.com/microsoft/RD-Agent) — Research and development (R&D) is crucial for the enhancement of industrial productivity, especially in the AI era, where the core aspects of R&D are mainly focused on data and models. `Python` · ⭐ 16,052 · forks 2,195 · updated 2026-12-10 · license MIT
- [NoFxAiOS/nofx](https://github.com/NoFxAiOS/nofx) — Your AI trading terminal assistant for US stocks, commodities, forex, and crypto. `Go` · ⭐ 13,507 · forks 3,119 · updated 2026-12-28 · license AGPL-3.0
- [ValueCell-ai/valuecell](https://github.com/ValueCell-ai/valuecell) — ValueCell is a community-driven, multi-agent platform for financial applications. `Python` · ⭐ 11,085 · forks 1,800 · updated 2026-03-09 · license Apache-2.0
- [AI4Finance-Foundation/FinRobot](https://github.com/AI4Finance-Foundation/FinRobot) — FinRobot: An Open-Source AI Agent Platform for Financial Applications using Large Language Models `Python` · ⭐ 8,672 · forks 1,476 · updated 2027-01-01 · license Apache-2.0
- [The-Swarm-Corporation/AutoHedge](https://github.com/The-Swarm-Corporation/AutoHedge) — Build your autonomous hedge fund in minutes. AutoHedge harnesses the power of swarm intelligence and AI agents to automate market analysis, risk management, and trade execution. `Python` · ⭐ 6,867 · forks 998 · updated 2026-05-11 · license MIT
- [alsk1992/CloddsBot](https://github.com/alsk1992/CloddsBot) — Open Source AI trading agent that operates autonomously across 1000+ markets - Polymarket, Kalshi, Binance, Hyperliquid, Solana DEXs, 5 EVM chains. `TypeScript` · ⭐ 3,267 · forks 418 · updated 2026-12-11 · license MIT
- [Lumiwealth/lumibot](https://github.com/Lumiwealth/lumibot) — Python trading framework with AI agents that actually place the trade. Backtest, paper and live trade on 12 brokers: stocks, options, futures, forex, crypto and prediction markets. `Python` · ⭐ 2,373 · forks 461 · updated 2027-01-01 · license GPL-3.0
- [chrisworsey55/atlas-gic](https://github.com/chrisworsey55/atlas-gic) — ATLAS by General Intelligence Capital — Self-improving AI trading agents using Karpathy-style autoresearch `Python` · ⭐ 2,475 · forks 439 · updated 2026-09-22 · custom license
- [jundizhou/easy-stock](https://github.com/jundizhou/easy-stock) — A 股AI 投研工作台 `Go` · ⭐ 2,221 · forks 275 · updated 2026-12-31 · custom license
- [ZhuLinsen/alphasift](https://github.com/ZhuLinsen/alphasift) — AI 量化选股与公开验真引擎（A股/美/港/日/韩/台/印 7市场）：YAML多因子、公告排雷、14工具 STDIO MCP 与免费定时运行 \| AI stock screener (7 markets): red-flag filter, MCP & live T+N ledger `Python` · ⭐ 869 · forks 404 · updated 2026-12-31 · license Apache-2.0

### AI Models & Datasets

- [ByteSeedXpert/FinSearchComp](https://huggingface.co/datasets/ByteSeedXpert/FinSearchComp) — This repository contains the FinSearchComp dataset, a benchmark for evaluating financial search and reasoning capabilities of LLM-based agents, as presented in the paper FinSearchComp: Towards a… 🤗 · ❤️ 22 · ⬇️ 7,233 · updated 2025-10-27
- [gandush/nyse-market-microstructure-32](https://huggingface.co/datasets/gandush/nyse-market-microstructure-32) — This dataset delivers an enterprise-grade, unclipped empirical ground-truth archive for high-frequency trading (HFT), market microstructure research, dynamic Gamma Exposure ($Net\ GEX$) modeling, and… 🤗 · ❤️ 0 · ⬇️ 3,445 · updated 2026-12-30
- [VedantPadwal/quantitative-finance-reasoning](https://huggingface.co/datasets/VedantPadwal/quantitative-finance-reasoning) — This dataset contains question-answer pairs focused on quantitative finance, covering topics such as option pricing, stochastic calculus (Brownian motion, Itô's Lemma), probability theory, and… 🤗 · ❤️ 8 · ⬇️ 1,493 · updated 2025-05-01
- [Pltrr/btc15m-market-microstructure](https://huggingface.co/datasets/Pltrr/btc15m-market-microstructure) — This dataset is a research collection for Polymarket's 15-minute Bitcoin UP/DOWN markets. 🤗 · ❤️ 2 · ⬇️ 1,066 · updated 2026-08-30
- [JonusNattapong/Reinforcement-Learning-for-Gold-Trading-Model](https://huggingface.co/JonusNattapong/Reinforcement-Learning-for-Gold-Trading-Model) — This repository contains a Reinforcement Learning model trained using Proximal Policy Optimization (PPO) for trading XAUUSD (Gold vs US Dollar) on 15-minute timeframes. 🤗 · ❤️ 27 · ⬇️ 409 · updated 2025-12-23 · task reinforcement-learning
- [BlockDB/MEV-Arbitrage-Opportunities-Ethereum-And-EVM-Cryptocurrency-Data](https://huggingface.co/datasets/BlockDB/MEV-Arbitrage-Opportunities-Ethereum-And-EVM-Cryptocurrency-Data) — 0901 · blockdb_evm.b0901_arb_opportunities_v1 - Opportunities computed for active paths at a specific (block_number, tx_index, log_index). 🤗 · ❤️ 0 · ⬇️ 884 · updated 2026-04-04
- [BlockDB/MEV-Arbitrage-Paths-Ethereum-And-EVM-Cryptocurrency-Data](https://huggingface.co/datasets/BlockDB/MEV-Arbitrage-Paths-Ethereum-And-EVM-Cryptocurrency-Data) — 0801 · blockdb_evm.b0801_arb_paths_v1 - Undirected arbitrage cycle topology (paths). 🤗 · ❤️ 0 · ⬇️ 850 · updated 2026-04-06
- [ParallelLLC/algorithmic_trading](https://huggingface.co/ParallelLLC/algorithmic_trading) — Default market data is Yahoo Finance (yfinance>=1.0), not simulated prices. The simulator exists for offline tests (--source synthetic or ALGOTRADER_OFFLINE=1 with source=auto). 🤗 · ❤️ 30 · ⬇️ 117 · updated 2026-08-15 · task reinforcement-learning
- [salarking/Multi-Agent_Reinforcement_Learning_Trading_System_Models](https://huggingface.co/salarking/Multi-Agent_Reinforcement_Learning_Trading_System_Models) — This repository contains trained Deep Reinforcement Learning agents for automated stock trading. 🤗 · ❤️ 30 · ⬇️ 88 · updated 2026-02-18 · task reinforcement-learning
- [sanjaydoss/Multi-Agent_Reinforcement_Learning_Trading_System_Data](https://huggingface.co/datasets/sanjaydoss/Multi-Agent_Reinforcement_Learning_Trading_System_Data) — This dataset contains historical OHLCV (Open, High, Low, Close, Volume) data for AAPL, MSFT, and GOOGL, pre-processed for Reinforcement Learning based trading systems. 🤗 · ❤️ 7 · ⬇️ 151 · updated 2026-09-03

### Time Series Analysis & Econometrics

- [google-research/timesfm](https://github.com/google-research/timesfm) — TimesFM (Time Series Foundation Model) is a pretrained time-series foundation model developed by Google Research for time-series forecasting. `Python` · ⭐ 36,784 · forks 3,663 · updated 2026-12-17 · license Apache-2.0
- [statsmodels/statsmodels](https://github.com/statsmodels/statsmodels) — Statsmodels: statistical modeling and econometrics in Python `Python` · ⭐ 11,863 · forks 3,781 · updated 2027-01-01 · license BSD-3-Clause
- [borisbanushev/stockpredictionai](https://github.com/borisbanushev/stockpredictionai) — In this noteboook I will create a complete process for predicting stock price movements. Follow along and we will achieve some pretty good results. `JavaScript` · ⭐ 5,613 · forks 1,860 · updated 2025-08-19 · no license
- [amazon-science/chronos-forecasting](https://github.com/amazon-science/chronos-forecasting) — Chronos: Pretrained Models for Time Series Forecasting `Python` · ⭐ 6,660 · forks 826 · updated 2026-12-28 · license Apache-2.0
- [awslabs/gluonts](https://github.com/awslabs/gluonts) — Probabilistic time series modeling in Python `Python` · ⭐ 5,280 · forks 867 · updated 2026-12-18 · license Apache-2.0
- [py-why/EconML](https://github.com/py-why/EconML) — ALICE (Automated Learning and Intelligence for Causation and Economics) is a Microsoft Research project aimed at applying Artificial Intelligence concepts to economic decision making. `Jupyter Notebook` · ⭐ 4,908 · forks 850 · updated 2026-12-21 · custom license
- [Nixtla/statsforecast](https://github.com/Nixtla/statsforecast) — Lightning fast forecasting with statistical and econometric models. `Python` · ⭐ 5,066 · forks 488 · updated 2026-12-28 · license Apache-2.0
- [Nixtla/nixtla](https://github.com/Nixtla/nixtla) — TimeGPT-2.1: production ready pre-trained Time Series Foundation Model for forecasting and anomaly detection. Generative pretrained transformer for time series trained on over 100B data points. `Jupyter Notebook` · ⭐ 4,074 · forks 347 · updated 2026-12-30 · custom license
- [matheusfacure/python-causality-handbook](https://github.com/matheusfacure/python-causality-handbook) — Causal Inference for the Brave and True. A light-hearted yet rigorous approach to learning about impact estimation and causality. `Jupyter Notebook` · ⭐ 3,539 · forks 629 · updated 2026-10-06 · license MIT
- [bashtage/arch](https://github.com/bashtage/arch) — ARCH models in Python `Python` · ⭐ 1,762 · forks 372 · updated 2027-01-01 · custom license
- [alkaline-ml/pmdarima](https://github.com/alkaline-ml/pmdarima) — A statistical library designed to fill the void in Python's time series analysis capabilities, including the equivalent of R's auto.arima function. `Python` · ⭐ 1,744 · forks 265 · updated 2026-10-19 · license MIT
- [SalesforceAIResearch/uni2ts](https://github.com/SalesforceAIResearch/uni2ts) — Unified Training of Universal Time Series Forecasting Transformers `Jupyter Notebook` · ⭐ 1,646 · forks 225 · updated 2026-06-02 · license Apache-2.0
- [time-series-foundation-models/lag-llama](https://github.com/time-series-foundation-models/lag-llama) — Lag-Llama: Towards Foundation Models for Probabilistic Time Series Forecasting `Python` · ⭐ 1,611 · forks 202 · updated 2025-06-06 · license Apache-2.0
- [rsvp/fecon235](https://github.com/rsvp/fecon235) — Notebooks for financial economics. `Jupyter Notebook` · ⭐ 1,285 · forks 348 · updated 2023-01-20 · custom license
- [Nixtla/mlforecast](https://github.com/Nixtla/mlforecast) — Scalable machine learning for time series forecasting. `Python` · ⭐ 1,334 · forks 183 · updated 2026-12-31 · license Apache-2.0
- [xieliaing/CausalInferenceIntro](https://github.com/xieliaing/CausalInferenceIntro) — Causal Inference for the Brave and True的中文翻译版。全部代码基于Python，适用于计量经济学、量化社会学、策略评估等领域。英文版原作者：Matheus Facure `Jupyter Notebook` · ⭐ 973 · forks 168 · updated 2026-03-16 · license MIT
- [vikjam/mostly-harmless-replication](https://github.com/vikjam/mostly-harmless-replication) — Replication of tables and figures from "Mostly Harmless Econometrics" in Stata, R, Python and Julia. `Stata` · ⭐ 664 · forks 321 · updated 2025-06-29 · no license
- [moment-timeseries-foundation-model/moment](https://github.com/moment-timeseries-foundation-model/moment) — MOMENT: A Family of Open Time-series Foundation Models, ICML'24 `TypeScript` · ⭐ 899 · forks 122 · updated 2026-02-10 · license MIT
- [Nixtla/hierarchicalforecast](https://github.com/Nixtla/hierarchicalforecast) — Probabilistic Hierarchical forecasting with statistical and econometric methods. `Python` · ⭐ 782 · forks 111 · updated 2026-12-14 · license Apache-2.0
- [business-science/timetk](https://github.com/business-science/timetk) — Time series analysis in the `tidyverse` `R` · ⭐ 642 · forks 104 · updated 2025-08-29 · no license

## Asset Class Specialties & Pricing

### Derivatives & Options Pricing

- [FinancePy-Org/FinancePy](https://github.com/FinancePy-Org/FinancePy) — A Python Finance Library that focuses on the pricing and risk-management of Financial Derivatives, including fixed-income, equity, FX and credit derivatives. `Python` · ⭐ 3,310 · forks 539 · updated 2026-12-31 · license GPL-3.0
- [jasonstrimpel/volatility-trading](https://github.com/jasonstrimpel/volatility-trading) — A complete set of volatility estimators based on Euan Sinclair's Volatility Trading `Python` · ⭐ 1,987 · forks 418 · updated 2024-10-21 · license GPL-3.0
- [dbrojas/optlib](https://github.com/dbrojas/optlib) — A library for financial options pricing written in Python. `Python` · ⭐ 1,649 · forks 233 · updated 2026-12-30 · license MIT
- [dedwards25/Python_Option_Pricing](https://github.com/dedwards25/Python_Option_Pricing) — An libary to price financial options written in Python. Includes: Black Scholes, Black 76, Implied Volatility, American, European, Asian, Spread Options `Jupyter Notebook` · ⭐ 852 · forks 163 · updated 2025-05-13 · license MIT
- [JasGujral/Quantsbin](https://github.com/JasGujral/Quantsbin) — Option pricing and derivatives analytics in Python: Black-Scholes, binomial, Monte Carlo, greeks, strategies `Python` · ⭐ 669 · forks 91 · updated 2026-11-18 · license MIT
- [jkirkby3/PROJ_Option_Pricing_Matlab](https://github.com/jkirkby3/PROJ_Option_Pricing_Matlab) — Quant Option Pricing - Exotic/Vanilla: Barrier, Asian, European, American, Parisian, Lookback, Cliquet, Variance Swap, Swing, Forward Starting, Step, Fader `MATLAB` · ⭐ 210 · forks 81 · updated 2024-11-19 · license MIT
- [just-krivi/option-pricing-models](https://github.com/just-krivi/option-pricing-models) — Simple python/streamlit web app for European option pricing using Black-Scholes model, Monte Carlo simulation and Binomial model. Spot prices for the underlying are fetched from Yahoo Finance API. `Python` · ⭐ 335 · forks 80 · updated 2025-01-17 · no license
- [nl2992/fourier-option-pricer](https://github.com/nl2992/fourier-option-pricer) — Characteristic-function option pricing in Python: 27 models, 15 Fourier engines (COS, CONV, Carr-Madan, SINC, SWIFT, PROJ, contour), exotics, Greeks and calibration, validated against published… `Jupyter Notebook` · ⭐ 304 · forks 27 · updated 2026-12-20 · license MIT
- [boyac/pyOptionPricing](https://github.com/boyac/pyOptionPricing) — Option pricing based on Black-Scholes processes, Monte-Carlo simulations with Geometric Brownian Motion, historical volatility, implied volatility, Greeks hedging `Python` · ⭐ 318 · forks 34 · updated 2025-02-24 · custom license
- [JuliaComputing/Miletus.jl](https://github.com/JuliaComputing/Miletus.jl) — Writing financial contracts in Julia `Julia` · ⭐ 93 · forks 24 · updated 2026-12-30 · custom license
- [jkirkby3/fypy](https://github.com/jkirkby3/fypy) — Vanilla and exotic option pricing library to support quantitative R&D. `Python` · ⭐ 156 · forks 31 · updated 2025-02-27 · license MIT
- [yzoz/python-option-calculator](https://github.com/yzoz/python-option-calculator) — Vanilla option pricing and visualisation using Black-Scholes model in pure Python `Python` · ⭐ 137 · forks 44 · updated 2026-10-11 · license MIT
- [federicomariamassari/willowtree](https://github.com/federicomariamassari/willowtree) — Robust and flexible Python implementation of the willow tree lattice for derivatives pricing. `Python` · ⭐ 396 · forks 41 · updated 2018-07-14 · license MIT
- [yassinemaaroufi/MibianLib](https://github.com/yassinemaaroufi/MibianLib) — Python Options Pricing Library `Python` · ⭐ 288 · forks 85 · updated 2021-06-14 · no license
- [rmcd1024/derivmkts](https://github.com/rmcd1024/derivmkts) — R package for option pricing `HTML` · ⭐ 37 · forks 14 · updated 2026-02-12 · custom license
- [Aurokrishnaa/black-scholes-option-dashboard-aurokrishnaa](https://github.com/Aurokrishnaa/black-scholes-option-dashboard-aurokrishnaa) — A professional Black-Scholes Option Pricing & Risk Analysis Dashboard built by Aurokrishnaa R L using Python and Streamlit. Includes Greeks, P&L, Sensitivity Heatmaps and Implied Volatility. `Python` · ⭐ 72 · forks 1 · updated 2026-12-18 · license MIT
- [siddharthqs/RustyQLib](https://github.com/siddharthqs/RustyQLib) — RustyQlib: A quant library for derivative pricing and quantitative finance `Rust` · ⭐ 28 · forks 4 · updated 2026-12-18 · license MIT
- [VivekPa/BinomialOptModel](https://github.com/VivekPa/BinomialOptModel) — A python program to implement the discrete binomial option pricing model `Python` · ⭐ 83 · forks 32 · updated 2022-04-05 · license MIT
- [romanmichaelpaolucci/Algorithmic_Delta_Hedging](https://github.com/romanmichaelpaolucci/Algorithmic_Delta_Hedging) — A library for black-scholes euro options pricing, algorithmic delta hedging, and visualization `Python` · ⭐ 71 · forks 19 · updated 2020-01-05 · license MIT

### Fixed Income & Credit Models

- [attack68/rateslib](https://github.com/attack68/rateslib) — A fixed income library for pricing bonds and bond futures, and derivatives such as interest rate swaps (IRS), cross-currency swaps (XCS) and FX swaps. `N/A` · ⭐ 377 · forks 74 · updated 2026-12-31 · custom license
- [rust-dd/stochastic-rs](https://github.com/rust-dd/stochastic-rs) — High-performance quantitative finance in Rust and Python — 130+ stochastic processes, option pricing, calibration, fixed income, risk & copulas, with SIMD/GPU acceleration. `Rust` · ⭐ 206 · forks 11 · updated 2026-12-30 · license MIT
- [eddyzzl/marvis-risk-agent](https://github.com/eddyzzl/marvis-risk-agent) — MARVIS-Agent: all-purpose credit risk agent for model development, validation, data processing, feature engineering, and strategy workflows. `Python` · ⭐ 333 · forks 9 · updated 2026-12-03 · license MIT
- [wilsonfreitas/R-fixedincome](https://github.com/wilsonfreitas/R-fixedincome) — Fixed income tools for R `R` · ⭐ 65 · forks 25 · updated 2026-11-29 · custom license
- [attack68/book_irds3](https://github.com/attack68/book_irds3) — Code repository for Pricing and Trading Interest Rate Derivatives `Jupyter Notebook` · ⭐ 132 · forks 40 · updated 2022-10-29 · license GPL-3.0
- [ing-bank/skorecard](https://github.com/ing-bank/skorecard) — scikit-learn compatible tools for building credit risk acceptance models `Python` · ⭐ 120 · forks 34 · updated 2025-02-09 · license MIT
- [finlytics-hub/credit_risk_model](https://github.com/finlytics-hub/credit_risk_model) — A comprehensive credit risk model and scorecard using data from Lending Club `Jupyter Notebook` · ⭐ 157 · forks 82 · updated 2021-04-03 · license MIT
- [open-source-modelling/Nelson_Siegel_Svensson_python](https://github.com/open-source-modelling/Nelson_Siegel_Svensson_python) — Popular way to model the yield curve called Nelson-Siegel-Svennson algorithm. `Python` · ⭐ 21 · forks 5 · updated 2026-09-29 · license MIT
- [quantgirluk/Yield-Curves-Visual](https://github.com/quantgirluk/Yield-Curves-Visual) — A dash app showing Interactive Visualisation of the Yield Curve UK and US `Python` · ⭐ 46 · forks 4 · updated 2025-12-03 · license MIT
- [levist7/Credit_Risk_Modelling](https://github.com/levist7/Credit_Risk_Modelling) — Credit Risk Modelling \| Calculation of PD, LGD, EDA and EL with Machine Learning in Python `Jupyter Notebook` · ⭐ 96 · forks 39 · updated 2023-03-15 · license MIT
- [andreranza/pca-yield-curve-modelling](https://github.com/andreranza/pca-yield-curve-modelling) — Master's degree dissertation: Yield Curve Modeling with Principal component analysis. `R` · ⭐ 24 · forks 11 · updated 2025-06-12 · no license
- [jalajthanaki/credit-risk-modelling](https://github.com/jalajthanaki/credit-risk-modelling) — Credit Risk analysis by using Python and ML `Jupyter Notebook` · ⭐ 183 · forks 113 · updated 2017-11-20 · no license
- [shawn-y-sun/Credit_Risk_Model_LoanDefaults](https://github.com/shawn-y-sun/Credit_Risk_Model_LoanDefaults) — Credit Risk Modeling to Compute Expected Loss of Loans (logistic regression, linear regression) `Jupyter Notebook` · ⭐ 38 · forks 26 · updated 2024-02-26 · no license
- [simicd/smith-wilson-py](https://github.com/simicd/smith-wilson-py) — Implementation of the Smith-Wilson yield curve fitting algorithm in Python for interpolations and extrapolations of zero-coupon bond rates `Python` · ⭐ 23 · forks 8 · updated 2024-09-03 · license MIT
- [JakobLS/mlops-credit-risk](https://github.com/JakobLS/mlops-credit-risk) — MLOps for deploying a Credit Risk model `HTML` · ⭐ 39 · forks 14 · updated 2023-06-21 · no license
- [bernhard-pfann/pca-yield-curve-analytics](https://github.com/bernhard-pfann/pca-yield-curve-analytics) — Predictive yield curve modeling in reduced dimensionality `Jupyter Notebook` · ⭐ 46 · forks 18 · updated 2023-02-21 · no license
- [skasim/yield-curve](https://github.com/skasim/yield-curve) — A Python/Jupyter notebook project to understand the Yield Curve and its potential for forecasting a recession `Jupyter Notebook` · ⭐ 41 · forks 17 · updated 2022-09-02 · no license
- [vishnukanduri/Credit-Risk-Modeling-in-Python](https://github.com/vishnukanduri/Credit-Risk-Modeling-in-Python) — Modeled the credit risk associated with consumer loans. Performed exploratory data analysis (EDA), preprocessing of continuous and discrete variables using various techniques depending on the feature. `Jupyter Notebook` · ⭐ 102 · forks 36 · updated 2020-03-31 · no license
- [epogrebnyak/data-ust](https://github.com/epogrebnyak/data-ust) — US Treasuries Yield Curve Data `Python` · ⭐ 30 · forks 13 · updated 2022-03-12 · no license
- [ahgperrin/PyCurve](https://github.com/ahgperrin/PyCurve) — PyCurve : Python Yield Curve is a package created in order to interpolate yield curve, create parameterized curve and create stochastic simulation. `Python` · ⭐ 55 · forks 9 · updated 2021-08-28 · license MIT

### Foreign Exchange (FX) & Commodities

- [AgriQuantAI/AgriQuant-AI](https://github.com/AgriQuantAI/AgriQuant-AI) — AI-powered weather intelligence for agricultural commodity futures. Predicts price moves 48-72 hours early across OJ, Coffee, Cocoa, Sugar, Corn and Wheat using Claude Sonnet + satellite data `Python` · ⭐ 581 · forks 13 · updated 2026-05-26 · no license
- [bbcho/risktools-dev](https://github.com/bbcho/risktools-dev) — Risk tools for commodities trading and finance `Jupyter Notebook` · ⭐ 43 · forks 6 · updated 2026-08-30 · license GPL-3.0
- [NDelventhal/cot_reports](https://github.com/NDelventhal/cot_reports) — cot_reports is a Python library for fetching the Commitments of Trader reports of the Commodity Futures Trading Commission (CFTC). `Python` · ⭐ 206 · forks 55 · updated 2024-04-06 · license MIT
- [LowinLi/fushare](https://github.com/LowinLi/fushare) — A utility for fundamentals data of China commodity futures `Python` · ⭐ 309 · forks 86 · updated 2020-03-31 · no license
- [chengwei-wang-ucsc/GPlearn_finiance_stock_futures_extension](https://github.com/chengwei-wang-ucsc/GPlearn_finiance_stock_futures_extension) — This implementation contains the application of GPlearn's symbolic transformer on a commodity futures sector of the financial market. `Jupyter Notebook` · ⭐ 195 · forks 63 · updated 2022-06-10 · license MIT
- [tauadjm/FuturesAI](https://github.com/tauadjm/FuturesAI) — 中国商品期货ai自动交易系统 / AI Automated Trading System for Chinese Commodity Futures `Python` · ⭐ 22 · forks 7 · updated 2026-04-21 · license MIT
- [giorgosfatouros/Financial-Sentiment-Analysis-with-ChatGPT](https://github.com/giorgosfatouros/Financial-Sentiment-Analysis-with-ChatGPT) — This repository contains the code and supplementary materials for our research paper on financial sentiment analysis, where we explore the capabilities of ChatGPT 3.5 in the context of the foreign… `Python` · ⭐ 21 · forks 9 · updated 2023-11-07 · license MIT
- [raidastauras/Trading-Bot](https://github.com/raidastauras/Trading-Bot) — Code for automated FX trading `Python` · ⭐ 154 · forks 47 · updated 2018-01-22 · no license
- [darden1/tradingrrl](https://github.com/darden1/tradingrrl) — Implementations of FX trading with RRL `Python` · ⭐ 65 · forks 30 · updated 2018-11-14 · no license
- [AlexaYuqinD/RL-FX-Trading](https://github.com/AlexaYuqinD/RL-FX-Trading) — Reinforcement Learning in FX Trading `Jupyter Notebook` · ⭐ 29 · forks 16 · updated 2019-08-17 · no license
- [anthonyng2/FX-Trading-with-Python-and-Oanda](https://github.com/anthonyng2/FX-Trading-with-Python-and-Oanda) — No description provided. `Jupyter Notebook` · ⭐ 58 · forks 44 · updated 2017-08-14 · license MIT

### Crypto Quant

- [freqtrade/freqtrade](https://github.com/freqtrade/freqtrade) — Free, open source crypto trading bot `Python` · ⭐ 58,605 · forks 12,060 · updated 2026-12-31 · license GPL-3.0
- [Superalgos/Superalgos](https://github.com/Superalgos/Superalgos) — Free, open-source crypto trading bot, automated bitcoin / cryptocurrency trading software, algorithmic trading bots. `JavaScript` · ⭐ 5,886 · forks 5,985 · updated 2026-12-31 · license Apache-2.0
- [jesse-ai/jesse](https://github.com/jesse-ai/jesse) — An advanced trading bot written in Python `Python` · ⭐ 8,968 · forks 1,307 · updated 2026-12-29 · license MIT
- [Drakkar-Software/OctoBot](https://github.com/Drakkar-Software/OctoBot) — Free open source crypto trading bot to automate AI, Grid, DCA and TradingView strategies on Binance, Hyperliquid and 15+ exchanges, with a simple interface. `Python` · ⭐ 7,098 · forks 1,353 · updated 2026-12-29 · license GPL-3.0
- [CryptoSignal/Crypto-Signal](https://github.com/CryptoSignal/Crypto-Signal) — Github.com/CryptoSignal - Trading & Technical Analysis Bot - 4,100+ stars, 1,100+ forks `Python` · ⭐ 5,673 · forks 1,321 · updated 2024-07-07 · license MIT
- [chrisleekr/binance-trading-bot](https://github.com/chrisleekr/binance-trading-bot) — Automated Binance trading bot with pluggable strategies, historical backtesting, a live dashboard, and connect an AI agent over MCP `TypeScript` · ⭐ 5,657 · forks 1,165 · updated 2026-12-26 · license Apache-2.0
- [thrasher-corp/gocryptotrader](https://github.com/thrasher-corp/gocryptotrader) — A cryptocurrency trading bot and framework supporting multiple exchanges written in Golang. `Go` · ⭐ 3,469 · forks 948 · updated 2026-12-30 · license MIT
- [bmoscon/cryptofeed](https://github.com/bmoscon/cryptofeed) — Cryptocurrency Exchange Websocket Data Feed Handler `Python` · ⭐ 3,132 · forks 826 · updated 2026-12-30 · custom license
- [maxme/bitcoin-arbitrage](https://github.com/maxme/bitcoin-arbitrage) — Bitcoin arbitrage - opportunity detector `Python` · ⭐ 2,589 · forks 841 · updated 2024-10-20 · license MIT
- [whittlem/pycryptobot](https://github.com/whittlem/pycryptobot) — Python Crypto Bot (PyCryptoBot) `Python` · ⭐ 2,066 · forks 716 · updated 2026-03-26 · license Apache-2.0
- [nntaoli-project/goex](https://github.com/nntaoli-project/goex) — Cryptocurrency Exchange REST API SDK Wrapper Implemented With the golang, Supporting OKX, Binance `Go` · ⭐ 2,006 · forks 645 · updated 2026-12-31 · license MIT
- [herve76/node-binance-trader](https://github.com/herve76/node-binance-trader) — Cryptocurrency Trading Strategy & Portfolio Management Development Framework for Binance. `TypeScript` · ⭐ 1,222 · forks 365 · updated 2024-08-19 · license MIT
- [Melelery/c-binance-futures-quant](https://github.com/Melelery/c-binance-futures-quant) — low-cost, high-efficiency, easy-to-implement `Python` · ⭐ 863 · forks 396 · updated 2025-04-10 · no license
- [gbeced/basana](https://github.com/gbeced/basana) — A Python async and event driven framework for algorithmic trading, with a focus on crypto currencies. `Python` · ⭐ 877 · forks 114 · updated 2026-11-06 · custom license
- [51bitquant/howtrader](https://github.com/51bitquant/howtrader) — Howtrader: A crypto quant framework for developing, backtesting, and executing your own trading strategies. Seamlessly integrates with TradingView and other third-party signals. `Python` · ⭐ 979 · forks 337 · updated 2026-06-07 · license MIT
- [lefnire/tforce_btc_trader](https://github.com/lefnire/tforce_btc_trader) — TensorForce Bitcoin Trading Bot `Jupyter Notebook` · ⭐ 832 · forks 229 · updated 2019-02-13 · license AGPL-3.0
- [Paulescu/hands-on-train-and-deploy-ml](https://github.com/Paulescu/hands-on-train-and-deploy-ml) — Train and Deploy an ML REST API to predict crypto prices, in 10 steps `Python` · ⭐ 890 · forks 134 · updated 2024-05-29 · license MIT
- [coinrust/crex](https://github.com/coinrust/crex) — A Golang cryptocurrency trading API & Library. Support Binance, BitMEX, Deribit, Bybit, Huobi DM, OKEX Futures and more. `Go` · ⭐ 549 · forks 157 · updated 2022-10-06 · license MIT
- [markcheno/go-quote](https://github.com/markcheno/go-quote) — Yahoo finance/Google finance/Coinbase/Bittrex/Binance/Tiingo historical quote downloader library and cli written in golang `Go` · ⭐ 347 · forks 82 · updated 2026-08-20 · license MIT
- [crypto-crawler/crypto-crawler-rs](https://github.com/crypto-crawler/crypto-crawler-rs) — A rock-solid cryptocurrency crawler library. `Rust` · ⭐ 268 · forks 79 · updated 2023-03-19 · license Apache-2.0

### DeFi & MEV

- [PBS-Foundation/mev-boost](https://github.com/PBS-Foundation/mev-boost) — MEV-Boost allows Ethereum validators to source high-MEV blocks from a competitive builder marketplace `Go` · ⭐ 1,459 · forks 300 · updated 2026-12-31 · license MIT
- [flashbots/rbuilder](https://github.com/flashbots/rbuilder) — rbuilder is a blazingly fast, state of the art Ethereum MEV-Boost block builder written in Rust `Rust` · ⭐ 580 · forks 222 · updated 2026-09-09 · license Apache-2.0
- [gauss314/defi](https://github.com/gauss314/defi) — Tools for use in DeFi. Impermanent Loss calculations, staking and farming strategies, coingecko and pancakeswap API queries, liquidity pools and more `Python` · ⭐ 613 · forks 147 · updated 2024-03-02 · license MIT
- [bancorprotocol/contracts-v3](https://github.com/bancorprotocol/contracts-v3) — Bancor is a decentralized trading and yield protocol. `TypeScript` · ⭐ 146 · forks 50 · updated 2026-12-23 · custom license
- [marksantiago290/Ethereum-MEV-BOT](https://github.com/marksantiago290/Ethereum-MEV-BOT) — A sophisticated Maximal Extractable Value (MEV) bot designed for the Binance Smart Chain (BSC) and Ethereum (ETH) networks. `Rust` · ⭐ 76 · forks 35 · updated 2025-11-25 · license MIT
- [mev-fyi/data](https://github.com/mev-fyi/data) — The open-source repository mev.fyi aggregates research on Maximal Extractable Value (MEV). Explore curated academic papers, community contributions, and educational content on MEV and related topics. `Python` · ⭐ 68 · forks 6 · updated 2025-08-20 · license MIT
- [kupietools/excel-liquidity-pool-simulator](https://github.com/kupietools/excel-liquidity-pool-simulator) — Excel spreadsheet model simulating a Uniswap AMM liquidity pool, using exact calculations from Uniswap Core contracts. `N/A` · ⭐ 38 · forks 10 · updated 2024-05-04 · custom license
- [sambacha/Procedural-Approaches-Towards-MEV](https://github.com/sambacha/Procedural-Approaches-Towards-MEV) — Preprint, Procedural approaches towards Maximal Extracted Value `TeX` · ⭐ 48 · forks 12 · updated 2023-03-29 · no license
- [makemake-kbo/sdhasidhas](https://github.com/makemake-kbo/sdhasidhas) — v4 hook to automatically hedge impermanent loss with options `Solidity` · ⭐ 31 · forks 2 · updated 2023-07-23 · license MIT

## Portfolio Construction & Risk Management

### Portfolio Optimization

- [PyPortfolio/PyPortfolioOpt](https://github.com/PyPortfolio/PyPortfolioOpt) — Financial portfolio optimization in python, including classical efficient frontier, Black-Litterman, Hierarchical Risk Parity `Jupyter Notebook` · ⭐ 6,305 · forks 1,224 · updated 2026-07-07 · license MIT
- [dcajasn/Riskfolio-Lib](https://github.com/dcajasn/Riskfolio-Lib) — Portfolio Optimization in Python `C++` · ⭐ 4,740 · forks 768 · updated 2026-12-26 · license BSD-3-Clause
- [tradytics/eiten](https://github.com/tradytics/eiten) — Statistical and Algorithmic Investing Strategies for Everyone `Python` · ⭐ 3,351 · forks 373 · updated 2026-12-12 · license GPL-3.0
- [skfolio/skfolio](https://github.com/skfolio/skfolio) — Python library for portfolio optimization and risk models, built on scikit-learn `Python` · ⭐ 2,857 · forks 393 · updated 2027-01-01 · license BSD-3-Clause
- [fmilthaler/FinQuant](https://github.com/fmilthaler/FinQuant) — A program for financial portfolio management, analysis and optimisation. `Python` · ⭐ 1,858 · forks 247 · updated 2023-11-04 · license MIT
- [cvxgrp/cvxportfolio](https://github.com/cvxgrp/cvxportfolio) — Portfolio optimization and back-testing. `Python` · ⭐ 1,358 · forks 313 · updated 2026-04-27 · license GPL-3.0
- [jankrepl/deepdow](https://github.com/jankrepl/deepdow) — Portfolio optimization with deep learning. `Python` · ⭐ 1,207 · forks 172 · updated 2024-01-24 · license Apache-2.0
- [convexfi/riskparity.py](https://github.com/convexfi/riskparity.py) — Fast and scalable construction of risk parity portfolios `Python` · ⭐ 327 · forks 76 · updated 2026-08-31 · license MIT
- [fortitudo-tech/fortitudo.tech](https://github.com/fortitudo-tech/fortitudo.tech) — Entropy Pooling views and stress testing combined with Conditional Value-at-Risk (CVaR) portfolio optimization in Python. `Python` · ⭐ 316 · forks 57 · updated 2026-12-17 · license GPL-3.0
- [lequant40/portfolio_allocation_js](https://github.com/lequant40/portfolio_allocation_js) — A JavaScript library to allocate and optimize financial portfolios. `JavaScript` · ⭐ 186 · forks 34 · updated 2023-03-03 · license MIT
- [dppalomar/pob](https://github.com/dppalomar/pob) — Supporting data package for the Portfolio Optimization Book `R` · ⭐ 26 · forks 3 · updated 2026-11-01 · license GPL-3.0
- [dppalomar/riskParityPortfolio](https://github.com/dppalomar/riskParityPortfolio) — Design of Risk Parity Portfolios `R` · ⭐ 122 · forks 31 · updated 2022-11-15 · license GPL-3.0
- [cvxgrp/cvxrisk](https://github.com/cvxgrp/cvxrisk) — Portfolio risk management via convex optimization — interchangeable risk models behind one abstract interface, solved directly with Clarabel `Python` · ⭐ 34 · forks 4 · updated 2027-01-01 · license MIT
- [r-brown/GammaLedger](https://github.com/r-brown/GammaLedger) — Master your trading performance by analyzing results, tracking portfolio dynamics, and optimizing options strategies for continuous improvement. `TypeScript` · ⭐ 24 · forks 4 · updated 2026-12-29 · license AGPL-3.0
- [BATCHSURE/Pension_Portfolio_Optimization_Black_Litterman_and_Optimal_Execution](https://github.com/BATCHSURE/Pension_Portfolio_Optimization_Black_Litterman_and_Optimal_Execution) — No description provided. `Python` · ⭐ 37 · forks 0 · updated 2026-03-05 · no license
- [manujajay/portfolio-optimize](https://github.com/manujajay/portfolio-optimize) — A simple Python package for optimizing investment portfolios using historical return data from Yahoo Finance. `Python` · ⭐ 106 · forks 15 · updated 2024-03-11 · license MIT
- [johnsoong216/pymarkowitz](https://github.com/johnsoong216/pymarkowitz) — Mean Variance (Markowitz) Portfolio Optimization and Beyond `Python` · ⭐ 65 · forks 16 · updated 2024-04-25 · license MIT

### Risk Modeling

- [codez0mb1e/resistance](https://github.com/codez0mb1e/resistance) — Pre-crisis Risk Management for Personal Finance `Jupyter Notebook` · ⭐ 606 · forks 38 · updated 2025-08-30 · license CC0-1.0
- [linsumaxwl/3.0-Financial-Ai-Systems](https://github.com/linsumaxwl/3.0-Financial-Ai-Systems) — Machine learning and optimization models designed to enhance financial system stability through portfolio optimization, risk forecasting, and network-based financial risk analysis. `Python` · ⭐ 284 · forks 49 · updated 2026-12-27 · license Apache-2.0
- [fortitudo-tech/pcrm-book](https://github.com/fortitudo-tech/pcrm-book) — Portfolio Construction and Risk Management book's Python code. `Jupyter Notebook` · ⭐ 220 · forks 60 · updated 2026-11-02 · license GPL-3.0
- [The-Swarm-Corporation/Volara](https://github.com/The-Swarm-Corporation/Volara) — An open source risk-management tool built for stock and security risk analysis `Python` · ⭐ 40 · forks 14 · updated 2025-10-23 · license MIT
- [open-risk/equinox](https://github.com/open-risk/equinox) — Equinox is an open source platform that supports the holistic risk management of sustainable finance projects `JavaScript` · ⭐ 53 · forks 18 · updated 2026-12-21 · license Apache-2.0
- [Stenvro/ApexAlgo](https://github.com/Stenvro/ApexAlgo) — Drag-and-drop algorithmic trading bot builder for crypto. Features live charting, built-in risk management (kill-switches), and asynchronous execution via FastAPI and CCXT. `Python` · ⭐ 60 · forks 18 · updated 2026-10-21 · license AGPL-3.0
- [Thomvanoorschot/zigma](https://github.com/Thomvanoorschot/zigma) — Zigma is an algorithmic trading framework built with the Zig programming language, leveraging an actor-based concurrency model. `Zig` · ⭐ 103 · forks 11 · updated 2025-08-03 · license MIT
- [hamaadshah/market_risk_gan_tensorflow](https://github.com/hamaadshah/market_risk_gan_tensorflow) — Using Bidirectional Generative Adversarial Networks to estimate Value-at-Risk for Market Risk Management using TensorFlow. `Python` · ⭐ 98 · forks 43 · updated 2023-02-15 · license Apache-2.0
- [MBKraus/Python_Portfolio__VaR_Tool](https://github.com/MBKraus/Python_Portfolio__VaR_Tool) — Python-based portfolio / stock widget which sources data from Yahoo Finance and calculates different types of Value-at-Risk (VaR) metrics and many other (ex-post) risk/return characteristics both on… `Python` · ⭐ 123 · forks 42 · updated 2021-02-17 · no license
- [cvxgrp/exp_util_gm_portfolio_opt](https://github.com/cvxgrp/exp_util_gm_portfolio_opt) — Minimal entropic value at risk (EVaR) portfolio construction under a Gaussian mixture model of returns. `Python` · ⭐ 24 · forks 5 · updated 2024-05-08 · no license
- [EmanuelSommer/portvine](https://github.com/EmanuelSommer/portvine) — Portfolio level (un)conditional risk measure estimation for backtesting using Vine Copula and ARMA-GARCH models. `R` · ⭐ 25 · forks 5 · updated 2024-01-22 · custom license
- [alaameloh/Stock-Risk-Analysis](https://github.com/alaameloh/Stock-Risk-Analysis) — Financial risk analysis on a stocks portfolio through the VaR (Value at Risk), using Monte Carlo Simulation and Multiple Linear Regression. `Jupyter Notebook` · ⭐ 21 · forks 6 · updated 2020-11-03 · no license
- [SharmaVidhiHaresh/Portfolio-Risk-Analysis-with-Python](https://github.com/SharmaVidhiHaresh/Portfolio-Risk-Analysis-with-Python) — Using a dataset of hedge fund indices, I had computed various risk parameters, explicitly Value at risk (VaR), drawdown and deviation from normality with Python. `Jupyter Notebook` · ⭐ 26 · forks 5 · updated 2020-08-10 · no license
- [datudar/equity-risk-model](https://github.com/datudar/equity-risk-model) — A fundamental equity risk model that decomposes the risk of a portfolio by factors and individual securities `Python` · ⭐ 48 · forks 18 · updated 2018-04-16 · license MIT

### Performance Analytics & Attribution

- [ranaroussi/quantstats](https://github.com/ranaroussi/quantstats) — Portfolio analytics for quants, written in Python `Python` · ⭐ 8,199 · forks 1,379 · updated 2026-11-02 · license Apache-2.0
- [quantopian/pyfolio](https://github.com/quantopian/pyfolio) — Portfolio and risk analytics in Python `Jupyter Notebook` · ⭐ 6,462 · forks 1,907 · updated 2023-12-23 · license Apache-2.0
- [quantopian/empyrical](https://github.com/quantopian/empyrical) — Common financial risk and performance metrics. Used by zipline and pyfolio. `Python` · ⭐ 1,532 · forks 476 · updated 2024-07-26 · license Apache-2.0
- [sigmafieldlabs/finalytics](https://github.com/sigmafieldlabs/finalytics) — High-performance portfolio analytics and optimisation engine written in Rust, with bindings for Python and JS. `Rust` · ⭐ 82 · forks 15 · updated 2026-12-28 · license Apache-2.0
- [Jebel-Quant/jquantstats](https://github.com/Jebel-Quant/jquantstats) — Time series and portfolio analytics for quantitative finance. `Python` · ⭐ 50 · forks 13 · updated 2026-12-30 · license MIT
- [ma4nn/pp-terminal](https://github.com/ma4nn/pp-terminal) — Your Analytics for Portfolio Performance `Python` · ⭐ 33 · forks 13 · updated 2026-12-30 · license GPL-3.0
- [boyac/pyFolio](https://github.com/boyac/pyFolio) — Performance attribution analysis, value investment, original investment ideas, alpha seeking `Jupyter Notebook` · ⭐ 20 · forks 6 · updated 2025-11-18 · custom license
- [yl2/pa](https://github.com/yl2/pa) — Performance Attribution for Equity Portfolios `R` · ⭐ 24 · forks 27 · updated 2023-08-21 · no license
- [justthetips/PerformanceAnalytics](https://github.com/justthetips/PerformanceAnalytics) — Performance Anayltics for Investment Portfolios `Python` · ⭐ 49 · forks 18 · updated 2020-02-09 · license MIT
- [lequant40/portfolio_analytics_js](https://github.com/lequant40/portfolio_analytics_js) — A JavaScript library to track and measure stock market portfolios performances. `JavaScript` · ⭐ 60 · forks 16 · updated 2017-06-21 · license MIT

## Market Data & Infrastructure

### Data and Feeds

- [openbq-org/OpenBB](https://github.com/openbq-org/OpenBB) — Open Data Platform for analysts, quants and AI agents. `Python` · ⭐ 77,308 · forks 8,132 · updated 2026-11-29 · custom license
- [Fincept-Corporation/FinceptTerminal](https://github.com/Fincept-Corporation/FinceptTerminal) — FinceptTerminal is a modern finance application offering advanced market analytics, investment research, and economic data tools, designed for interactive exploration and data-driven decision-making… `C++` · ⭐ 35,290 · forks 5,049 · updated 2026-12-29 · license AGPL-3.0
- [ranaroussi/yfinance](https://github.com/ranaroussi/yfinance) — Download market data from Yahoo! Finance's API `Python` · ⭐ 26,322 · forks 3,629 · updated 2026-12-31 · license Apache-2.0
- [akfamily/akshare](https://github.com/akfamily/akshare) — AKShare is an elegant and simple financial data interface library for Python, built for human beings! 开源财经数据接口库 `Python` · ⭐ 24,108 · forks 3,664 · updated 2026-12-31 · license MIT
- [Open-Dev-Society/OpenStock](https://github.com/Open-Dev-Society/OpenStock) — OpenStock is an open-source alternative to expensive market platforms. `TypeScript` · ⭐ 22,717 · forks 2,827 · updated 2026-12-30 · license AGPL-3.0
- [waditu/tushare](https://github.com/waditu/tushare) — TuShare is a utility for crawling historical data of China stocks `Python` · ⭐ 15,532 · forks 4,417 · updated 2024-03-13 · license BSD-3-Clause
- [JerBouma/FinanceDatabase](https://github.com/JerBouma/FinanceDatabase) — This is a database of 300.000+ symbols containing Equities, ETFs, Funds, Indices, Currencies, Cryptocurrencies and Money Markets. `Python` · ⭐ 9,806 · forks 1,029 · updated 2026-12-29 · license MIT
- [Hithink-Tech-Org/Financial-API](https://github.com/Hithink-Tech-Org/Financial-API) — 同花顺官方 A股金融数据服务，提供股票实时行情、历史行情、财务报表、指数、板块、涨停等数据，适用于 AI Agent、量化研究和应用开发，支持 API、MCP、CLI 和 Python。Official Tonghuashun (HiThink) A-share financial data service providing real-time and historical stock… `HTML` · ⭐ 8,404 · forks 815 · updated 2026-12-25 · license MIT
- [shidenggui/easyquotation](https://github.com/shidenggui/easyquotation) — 实时获取免费股票行情，支持新浪 / 腾讯(港股) / 集思录 `Python` · ⭐ 5,518 · forks 1,519 · updated 2026-02-28 · license MIT
- [Mathieu2301/TickWire](https://github.com/Mathieu2301/TickWire) — Open-source market data toolkit for TypeScript: official data sources, local indicators and backtests. `TypeScript` · ⭐ 6,200 · forks 1,083 · updated 2026-12-22 · license ISC
- [shinnytech/tqsdk-python](https://github.com/shinnytech/tqsdk-python) — 天勤量化开发包, 期货量化, 实时行情/历史数据/实盘交易 `Python` · ⭐ 5,220 · forks 797 · updated 2026-12-30 · license Apache-2.0
- [RomelTorres/alpha_vantage](https://github.com/RomelTorres/alpha_vantage) — A python wrapper for Alpha Vantage API for financial data. `Python` · ⭐ 4,951 · forks 786 · updated 2026-07-26 · license MIT
- [Micro-sheep/efinance](https://github.com/Micro-sheep/efinance) — efinance 是一个可以快速获取基金、股票、债券、期货数据的 Python 库，回测以及量化交易的好帮手！ `Python` · ⭐ 4,222 · forks 765 · updated 2026-07-17 · license MIT
- [pydata/pandas-datareader](https://github.com/pydata/pandas-datareader) — Extract data from a wide range of Internet sources into a pandas DataFrame. `Python` · ⭐ 3,295 · forks 706 · updated 2026-07-21 · custom license
- [dgunning/edgartools](https://github.com/dgunning/edgartools) — Read and analyze SEC EDGAR filings in Python. 10-K, 8-K, XBRL financials, Form 3/4/5, 13F, ADV — clean API, well-typed, MIT-licensed. `Python` · ⭐ 3,186 · forks 614 · updated 2027-01-01 · license MIT
- [FinMind/FinMind](https://github.com/FinMind/FinMind) — Open Data, more than 50 financial data. 提供超過 50 個金融資料(台股為主)，每天更新 https://finmind.github.io/ `HTML` · ⭐ 2,994 · forks 471 · updated 2027-01-01 · license Apache-2.0
- [financial-datasets/mcp-server](https://github.com/financial-datasets/mcp-server) — An MCP server for interacting with the Financial Datasets stock market API. `Python` · ⭐ 2,348 · forks 350 · updated 2025-06-05 · license MIT
- [cuemacro/findatapy](https://github.com/cuemacro/findatapy) — Python library to download market data via Bloomberg, Eikon, Quandl, Yahoo etc. `Python` · ⭐ 2,171 · forks 231 · updated 2026-07-02 · license Apache-2.0
- [alvarobartt/investpy](https://github.com/alvarobartt/investpy) — Financial Data Extraction from Investing.com with Python `Python` · ⭐ 1,876 · forks 377 · updated 2026-04-13 · license MIT
- [daniel3303/Equibles](https://github.com/daniel3303/Equibles) — Self-hosted, open-source financial data MCP server for AI agents — SEC filings, XBRL financials, 13F holdings, insider & congressional trades, short interest, FRED, CFTC/CBOE and daily prices across… `C#` · ⭐ 262 · forks 37 · updated 2027-01-01 · license AGPL-3.0

### Alternative Data & Web Scraping

- [je-suis-tm/web-scraping](https://github.com/je-suis-tm/web-scraping) — Detailed web scraping tutorials for dummies with financial data crawlers on Reddit WallStreetBets, CME (both options and futures), US Treasury, CFTC, LME, MacroTrends, SHFE and alternative data… `Python` · ⭐ 925 · forks 193 · updated 2022-02-01 · license Apache-2.0
- [guanquann/Stocksera](https://github.com/guanquann/Stocksera) — Finance application that provides more than 60 different alternative data to retail investors `JavaScript` · ⭐ 806 · forks 130 · updated 2024-08-19 · license MIT
- [mvkro1/Web-Scraper](https://github.com/mvkro1/Web-Scraper) — A Python-based web scraper for extracting financial data from multiple sources. `N/A` · ⭐ 34 · forks 0 · updated 2025-02-03 · no license
- [CMEGroupPublic/datamine_python](https://github.com/CMEGroupPublic/datamine_python) — Package for interacting with CME Datamine historical Market Data repository and Alternative Data source for CME Group Markets. `Python` · ⭐ 77 · forks 18 · updated 2020-06-23 · license BSD-3-Clause

### Time-Series Databases & Data Infrastructure

- [timescale/timescaledb](https://github.com/timescale/timescaledb) — A time-series database for high-performance real-time analytics packaged as a Postgres extension `C` · ⭐ 24,029 · forks 1,208 · updated 2026-12-31 · custom license
- [OpenTSDB/opentsdb](https://github.com/OpenTSDB/opentsdb) — A scalable, distributed Time Series Database. `Java` · ⭐ 5,062 · forks 1,227 · updated 2024-12-12 · license LGPL-2.1
- [man-group/arctic](https://github.com/man-group/arctic) — High performance datastore for time series and tick data `Python` · ⭐ 3,093 · forks 570 · updated 2024-04-08 · license LGPL-2.1
- [man-group/ArcticDB](https://github.com/man-group/ArcticDB) — ArcticDB is a high performance, serverless DataFrame database built for the Python Data Science ecosystem. `C++` · ⭐ 3,242 · forks 341 · updated 2027-01-01 · custom license
- [kairosdb/kairosdb](https://github.com/kairosdb/kairosdb) — Fast scalable time series database `Java` · ⭐ 1,754 · forks 339 · updated 2026-03-05 · license Apache-2.0
- [0b01/tectonicdb](https://github.com/0b01/tectonicdb) — Database for L2 orderbook `Rust` · ⭐ 753 · forks 97 · updated 2024-01-25 · custom license
- [kevinlawler/kerf1](https://github.com/kevinlawler/kerf1) — Kerf (Kerf1) is a columnar tick database and time-series language for Linux/OSX/BSD/iOS/Android. It is written in C and natively speaks JSON and SQL. `C` · ⭐ 549 · forks 41 · updated 2024-09-03 · no license
- [kevinlawler/kerf](https://github.com/kevinlawler/kerf) — Kerf (Kerf2) is a columnar tick database and time-series language for Linux/OSX/BSD/iOS/Android. It is written in C++ and natively speaks JSON and SQL. `C++` · ⭐ 38 · forks 6 · updated 2026-02-27 · license BSD-2-Clause

### Financial Visualization & Dashboards

- [koala73/worldmonitor](https://github.com/koala73/worldmonitor) — Open-source real-time global intelligence dashboard, REST API, and MCP server — live geopolitics, conflicts, shipping chokepoints, markets, and country risk. `TypeScript` · ⭐ 96,697 · forks 14,822 · updated 2027-01-01 · license AGPL-3.0
- [klinecharts/KLineChart](https://github.com/klinecharts/KLineChart) — Lightweight k-line chart that can be highly customized. Zero dependencies. Support mobile.（可高度自定义的轻量级k线图，无第三方依赖，支持移动端） `TypeScript` · ⭐ 4,474 · forks 1,057 · updated 2026-12-28 · license Apache-2.0
- [matplotlib/mplfinance](https://github.com/matplotlib/mplfinance) — Financial Markets Data Visualization using Matplotlib `Python` · ⭐ 4,514 · forks 686 · updated 2024-08-08 · custom license
- [andredumas/techan.js](https://github.com/andredumas/techan.js) — A visual, technical analysis and charting (Candlestick, OHLC, indicators) library built on D3. `JavaScript` · ⭐ 2,431 · forks 517 · updated 2020-10-02 · license MIT
- [highfestiva/finplot](https://github.com/highfestiva/finplot) — Performant and effortless finance plotting for Python `Python` · ⭐ 1,190 · forks 214 · updated 2026-09-24 · license MIT
- [bonguynvan/tradecanvas](https://github.com/bonguynvan/tradecanvas) — TradeCanvas, the open-source chart library for trading apps: candlesticks to Renko, 138 indicators, 76 drawing tools and a full trading UI (orders on the chart, replay, depth). `TypeScript` · ⭐ 188 · forks 78 · updated 2027-01-01 · license MIT
- [Kernel-Hunter/kandle](https://github.com/Kernel-Hunter/kandle) — Free, open-source charts for crypto, stocks and forex that your AI agent can drive. `TypeScript` · ⭐ 92 · forks 21 · updated 2026-12-25 · license MIT
- [makeev/alphai-tui](https://github.com/makeev/alphai-tui) — Open-source, Bloomberg-style stock dashboard for the terminal: live quotes and candlestick charts next to AI-scored news, SEC Form 4 insider filings and earnings reads from AlphAI. `Rust` · ⭐ 118 · forks 5 · updated 2026-12-30 · license MIT
- [Go-Quant/goquant](https://github.com/Go-Quant/goquant) — GoQuant is a powerful Go framework designed for financial data analysis and visualizations, with no boundaries! `Go` · ⭐ 31 · forks 5 · updated 2024-09-17 · custom license
- [MySybil/tradier-options-plotter](https://github.com/MySybil/tradier-options-plotter) — Quick little Python CLI tool for plotting options price history. Powered by Tradier's Sandbox API. `Python` · ⭐ 72 · forks 17 · updated 2022-12-05 · no license
- [nancyyanyu/kafka_stock](https://github.com/nancyyanyu/kafka_stock) — A financial data processing and visualization platform using Apache Kafka, Apache Cassandra, and Bokeh. `Python` · ⭐ 74 · forks 25 · updated 2021-10-05 · license Apache-2.0

## Research, Papers & Career

### Research Papers & Articles

- [Optimal mean reversion trading: Mathematical analysis and practical applications](https://books.google.com/books?hl=en&lr=&id=b2HFCwAAQBAJ&oi=fnd&pg=PR5&dq=mean+reversion+trading&ots=8B0_zXzqW9&sig=T5hkSXY-zH1m0kgeWxT7A5WVdkQ) — T Leung and X Li, 2015. … Motivated by the industry practice of pairs trading, we study the optimal timing strategies for trading a mean-reverting price spread.
- [A century of evidence on trend-following investing](https://papers.ssrn.com/sol3/papers.cfm?abstract_id=2993026) — B Hurst et al., 2017. … Further, we find that a trend-following strategy has performed relatively similarly across a variety of economic environments, and provided…
- [Applying deep learning to enhance momentum trading strategies in stocks](https://cs229.stanford.edu/proj2013/TakeuchiLee-ApplyingDeepLearningToEnhanceMomentumTradingStrategiesInStocks.pdf) — L Takeuchi and YYA Lee, 2013. We use an autoencoder composed of stacked restricted Boltzmann machines to extract features from the history of individual stock prices.
- [Computational learning techniques for intraday FX trading using popular technical indicators](https://ieeexplore.ieee.org/abstract/document/935088/) — MAH Dempster et al., 2001. … (intraday) foreign exchange trading is examined.
- [Optimal mean reversion trading with transaction costs and stop-loss exit](https://www.worldscientific.com/doi/abs/10.1142/S021902491550020X) — T Leung and X Li, 2015. … Motivated by the industry practice of pairs trading, we study the optimal timing strategies for trading a mean-reverting price spread.
- [Trend following](https://books.google.com/books?hl=en&lr=&id=Fy6Ep6qeL98C&oi=fnd&pg=PR9&dq=trend+following+strategy&ots=EW4q0TZEPC&sig=RFA74KzdwqhdLssmJjZrVXJo2aY) — MW Covel, 2006. … reference to what I believe is the single best strategy to consistently make money in the markets.
- [Profitable momentum trading strategies for individual investors](https://link.springer.com/article/10.1007/s11408-015-0246-4) — B Foltice and T Langer, 2015. … due to high trading costs.
- [Enhancing risk-adjusted performance of stock market intraday trading with neuro-fuzzy systems](https://www.sciencedirect.com/science/article/pii/S0925231214004470) — V Vella and WL Ng, 2014. … high-frequency returns can be predicted by making use of buy and sell signals as inputs and use this information to build a profitable trading…
- [PAMR: Passive aggressive mean reversion strategy for portfolio selection](https://link.springer.com/article/10.1007/s10994-012-5281-z) — B Li et al., 2012. … approach relies upon the mean reversion relation of financial … can effectively exploit the mean reversion property of markets.
- [Stock trading rule discovery with an evolutionary trend following model](https://www.sciencedirect.com/science/article/pii/S0957417414004758) — Y Hu et al., 2015. … trend following is one of most useful trading strategies in investment practice.
- [CAST: A Cross-Asset State-Space Trading System for Drawdown Control in Stock Markets](https://arxiv.org/abs/2609.14205) — Yu Peng et al., 2026. Managing drawdown, the peak-to-trough decline in an investment portfolio's value, is a precondition for long-term survival in practical investment…
- [What LLM Trading Agents Actually Do in Production: A Six-Month, Population-Scale Record from Two Fleets](https://arxiv.org/abs/2609.05663) — T. J. Barton et al., 2026. We present a continuous, population-scale measurement record of autonomous language-model trading agents operating in production across two systems…
- [AgonAlpha: Autonomous Alpha Discovery via Prompt Economy and Scalable Agentic Search](https://arxiv.org/abs/2608.11250) — Weicheng Ye et al., 2026. Language models can propose many plausible trading factors, but an autonomous research system must also allocate its evaluation budget, verify its…
- [AlphaCrafter: Harnessing Multi-Agent Workflows for Cross-Sectional Quantitative Trading](https://arxiv.org/abs/2605.05580) — Yishuo Yuan et al., 2026. Quantitative trading agents have demonstrated substantial promise in automating factor discovery, signal aggregation, and portfolio execution.
- [Operating-Layer Controls for Onchain Language-Model Agents Under Real Capital](https://arxiv.org/abs/2604.26091) — T. J. Barton et al., 2026. We study reliability in autonomous language-model agents that translate user mandates into validated tool actions under real capital.
- [QuantCode-Bench: A Benchmark for Evaluating the Ability of Large Language Models to Generate Executable Algorithmic Trading Strategies](https://arxiv.org/abs/2604.15151) — Alexey Khoroshilov et al., 2026. Large language models have demonstrated strong performance on general-purpose programming tasks, yet their ability to generate executable algorithmic…
- [FinMCP-Bench: Benchmarking LLM Agents for Real-World Financial Tool Use under the Model Context Protocol](https://arxiv.org/abs/2603.24943) — Jie Zhu et al., 2026. This paper introduces \textbf{FinMCP-Bench}, a novel benchmark for evaluating large language models (LLMs) in solving real-world financial problems…
- [Janus-Q: End-to-End Event-Driven Trading via Hierarchical-Gated Reward Modeling](https://arxiv.org/abs/2602.19919) — Xiang Li et al., 2026. Financial market movements are often driven by discrete financial events conveyed through news, whose impacts are heterogeneous, abrupt, and…
- [FactorMiner: A Self-Evolving Agent with Skills and Experience Memory for Financial Alpha Discovery](https://arxiv.org/abs/2602.14670) — Yanlong Wang et al., 2026. Formulaic alpha factor mining is a critical yet challenging task in quantitative investment, characterized by a vast search space and the need for…
- [AlphaForgeBench: Benchmarking End-to-End Trading Strategy Design with Large Language Models](https://arxiv.org/abs/2602.18481) — Wentao Zhang et al., 2026. The rapid advancement of Large Language Models (LLMs) has led to a surge of financial benchmarks, evolving from static knowledge evaluation toward…
- [QuantaAlpha: An Evolutionary Framework for LLM-Driven Alpha Mining](https://arxiv.org/abs/2602.07085) — Jun Han et al., 2026. Financial markets are noisy and non-stationary, making alpha mining highly sensitive to backtest noise and regime shifts.
- [FinDeepForecast: A Live Multi-Agent System for Benchmarking Deep Research Agents in Financial Forecasting](https://arxiv.org/abs/2601.05039) — Xiangyu Li et al., 2026. Deep Research (DR) Agents powered by advanced Large Language Models (LLMs) have fundamentally shifted the paradigm for completing complex research…
- [Alpha-R1: Alpha Screening with LLM Reasoning via Reinforcement Learning](https://arxiv.org/abs/2512.23515) — Zuoyou Jiang et al., 2025. Signal decay and regime shifts pose recurring challenges for data-driven investment strategies in non-stationary markets, where conventional…
- [StockMem: An Event-Reflection Memory Framework for Stock Forecasting](https://arxiv.org/abs/2512.02720) — He Wang et al., 2025. Stock price prediction is challenging due to market volatility and its sensitivity to real-time events.
- [TradeTrap: Are LLM-based Trading Agents Truly Reliable and Faithful?](https://arxiv.org/abs/2512.02261) — Lewen Yan et al., 2025. LLM-based trading agents are increasingly deployed in real-world financial markets to perform autonomous analysis and execution.
- [AI-Trader: Benchmarking Autonomous Agents in Real-Time Financial Markets](https://arxiv.org/abs/2512.10971) — Tianyu Fan et al., 2025. Large Language Models (LLMs) have demonstrated remarkable potential as autonomous agents, approaching human-expert performance through advanced…
- [Cognitive Alpha Mining via LLM-Driven Code-Based Evolution](https://arxiv.org/abs/2511.18850) — Fengyuan Liu et al., 2025. Discovering effective predictive signals, or "alphas," from financial data with high dimensionality and extremely low signal-to-noise ratio remains a…
- [FinRpt: Dataset, Evaluation System and LLM-based Multi-agent Framework for Equity Research Report Generation](https://arxiv.org/abs/2511.07322) — Song Jin et al., 2025. While LLMs have shown great success in financial tasks like stock prediction and question answering, their application in fully automating Equity…
- [AIA Forecaster: Technical Report](https://arxiv.org/abs/2511.07678) — Rohan Alur et al., 2025. This technical report describes the AIA Forecaster, a Large Language Model (LLM)-based system for judgmental forecasting using unstructured data.
- [RETuning: Upgrading Inference-Time Scaling for Stock Movement Prediction with Large Language Models](https://arxiv.org/abs/2510.21604) — Xueyuan Lin et al., 2025. Recently, large language models (LLMs) have demonstrated outstanding reasoning capabilities on mathematical and coding tasks.
- [Exploring the Synergy of Quantitative Factors and Newsflow Representations from Large Language Models for Stock Return Prediction](https://arxiv.org/abs/2510.15691) — Tian Guo and Emmanuel Hauptmann, 2025. In quantitative investing, return prediction supports various tasks, including stock selection, portfolio optimization, and risk management.
- [AlphaQuanter: An End-to-End Tool-Augmented Agentic Reinforcement Learning Framework for Stock Trading](https://arxiv.org/abs/2510.14264) — Zheye Deng et al., 2025. While Large Language Model (LLM) agents show promise in automated trading, they still face critical limitations.
- [FinDeepResearch: Evaluating Deep Research Agents in Rigorous Financial Analysis](https://arxiv.org/abs/2510.13936) — Fengbin Zhu et al., 2025. Deep Research (DR) agents, powered by advanced Large Language Models (LLMs), have recently garnered increasing attention for their capability in…
- [Trade in Minutes! Rationality-Driven Agentic System for Quantitative Financial Trading](https://arxiv.org/abs/2510.04787) — Zifan Song et al., 2025. Recent advancements in large language models (LLMs) and agentic systems have shown exceptional decision-making capabilities, revealing significant…
- [FinSearchComp: Towards a Realistic, Expert-Level Evaluation of Financial Search and Reasoning](https://arxiv.org/abs/2509.13160) — Liang Hu et al., 2025. Search has emerged as core infrastructure for LLM-based agents and is widely viewed as critical on the path toward more general intelligence.
- [Trading-R1: Financial Trading with LLM Reasoning via Reinforcement Learning](https://arxiv.org/abs/2509.11420) — Yijia Xiao et al., 2025. Developing professional, structured reasoning on par with human financial analysts and traders remains a central challenge in AI for finance, where…
- [QuantHarness: Price-Driven Multi-Agent LLMs for High-Frequency Trading](https://arxiv.org/abs/2509.09995) — Fei Xiong et al., 2025. Recent advances in Large Language Models (LLMs) have shown remarkable capabilities in financial reasoning and market understanding.
- [MM-ARC: Multimodal Adaptive Routing of Capital with Robustness-Audited Strategy Pools](https://arxiv.org/abs/2509.05080) — Yang Chen et al., 2025. Financial trading systems must convert multimodal market history into executable positions while limiting overfitting from repeated strategy search.
- [TradingAgents: Multi-Agents LLM Financial Trading Framework](https://arxiv.org/abs/2412.20138) — Yijia Xiao et al., 2024. Significant progress has been made in automated problem-solving using societies of agents powered by large language models (LLMs).
- [FinMem: A Performance-Enhanced LLM Trading Agent with Layered Memory and Character Design](https://arxiv.org/abs/2311.13743) — Yangyang Yu et al., 2023. Recent advancements in Large Language Models (LLMs) have exhibited notable efficacy in question-answering (QA) tasks across diverse domains.
- [FinanceBench: A New Benchmark for Financial Question Answering](https://arxiv.org/abs/2311.11944) — Pranab Islam et al., 2023. FinanceBench is a first-of-its-kind test suite for evaluating the performance of LLMs on open book financial question answering (QA).
- [Can ChatGPT Forecast Stock Price Movements? Return Predictability and Large Language Models](https://arxiv.org/abs/2304.07619) — Alejandro Lopez-Lira and Yuehua Tang, 2023. We document the capability of large language models (LLMs) like ChatGPT to predict stock market reactions from news headlines without direct…
- [BloombergGPT: A Large Language Model for Finance](https://arxiv.org/abs/2303.17564) — Shijie Wu et al., 2023. The use of NLP in the realm of financial technology is broad and complex, with applications ranging from sentiment analysis and named entity…
- [Financial Time Series Forecasting with Deep Learning : A Systematic Literature Review: 2005-2019](https://arxiv.org/abs/1911.13288) — Omer Berat Sezer et al., 2019. Financial time series forecasting is, without a doubt, the top choice of computational intelligence for finance researchers from both academia and…
- [FinBERT: Financial Sentiment Analysis with Pre-trained Language Models](https://arxiv.org/abs/1908.10063) — Dogu Araci, 2019. Financial sentiment analysis is a challenging task due to the specialized language and lack of labeled data in that domain.
- [Deep Learning in Asset Pricing](https://arxiv.org/abs/1904.00745) — Luyang Chen et al., 2019. We use deep neural networks to estimate an asset pricing model for individual stock returns that takes advantage of the vast amount of conditioning…
- [Deep Hedging](https://arxiv.org/abs/1802.03042) — Hans Bühler et al., 2018. We present a framework for hedging a portfolio of derivatives in the presence of market frictions such as transaction costs, market impact, liquidity…
- [Listening to Chaotic Whispers: A Deep Learning Framework for News-oriented Stock Trend Prediction](https://arxiv.org/abs/1712.02136) — Ziniu Hu et al., 2017. Stock trend prediction plays a critical role in seeking maximized profit from stock investment.
- [A Deep Reinforcement Learning Framework for the Financial Portfolio Management Problem](https://arxiv.org/abs/1706.10059) — Zhengyao Jiang et al., 2017. Financial portfolio management is the process of constant redistribution of a fund into different financial products.
- [Dragon-Kings, Black Swans and the Prediction of Crises](https://arxiv.org/abs/0907.4290) — Didier Sornette, 2009. We develop the concept of ``dragon-kings'' corresponding to meaningful outliers, which are found to coexist with power laws in the distributions of…

### Academic Resources

- [stefan-jansen/machine-learning-for-trading](https://github.com/stefan-jansen/machine-learning-for-trading) — Code for Machine Learning for Trading, 3rd edition — from data sourcing to live execution. `Jupyter Notebook` · ⭐ 22,868 · forks 5,937 · updated 2026-12-31 · license MIT
- [cantaro86/Financial-Models-Numerical-Methods](https://github.com/cantaro86/Financial-Models-Numerical-Methods) — Collection of notebooks about quantitative finance, with interactive python code. `Jupyter Notebook` · ⭐ 7,846 · forks 1,309 · updated 2026-10-05 · license AGPL-3.0
- [nickmccullum/algorithmic-trading-python](https://github.com/nickmccullum/algorithmic-trading-python) — The repository for freeCodeCamp's YouTube course, Algorithmic Trading in Python `Jupyter Notebook` · ⭐ 2,937 · forks 2,536 · updated 2024-06-20 · no license
- [LLMQuant/quant-wiki](https://github.com/LLMQuant/quant-wiki) — We are committed to the open-sourcing quantitative knowledge, aiming to bridge the information gap between the domestic and international quantitative finance industries. `N/A` · ⭐ 4,558 · forks 363 · updated 2026-04-16 · no license
- [chrisconlan/algorithmic-trading-with-python](https://github.com/chrisconlan/algorithmic-trading-with-python) — Source code for Algorithmic Trading with Python (2020) by Chris Conlan `Python` · ⭐ 3,553 · forks 621 · updated 2021-06-01 · custom license
- [yhilpisch/py4fi2nd](https://github.com/yhilpisch/py4fi2nd) — Jupyter Notebooks and code for Python for Finance (2nd ed., O'Reilly) by Yves Hilpisch. `Jupyter Notebook` · ⭐ 2,299 · forks 900 · updated 2025-06-06 · custom license
- [yhilpisch/py4at](https://github.com/yhilpisch/py4at) — Jupyter Notebooks and code for the book Python for Algorithmic Trading (O'Reilly) by Yves Hilpisch. `Jupyter Notebook` · ⭐ 863 · forks 389 · updated 2023-10-09 · custom license
- [LechGrzelak/Computational-Finance-Course](https://github.com/LechGrzelak/Computational-Finance-Course) — Here you will find materials for the course of Computational Finance `Python` · ⭐ 1,284 · forks 242 · updated 2024-03-01 · license BSD-3-Clause
- [LechGrzelak/QuantFinanceBook](https://github.com/LechGrzelak/QuantFinanceBook) — Quantitative Finance book `Python` · ⭐ 1,010 · forks 222 · updated 2025-04-14 · license BSD-3-Clause
- [PacktPublishing/Python-for-Finance-Cookbook](https://github.com/PacktPublishing/Python-for-Finance-Cookbook) — Python for Finance Cookbook, published by Packt `Jupyter Notebook` · ⭐ 801 · forks 278 · updated 2026-03-02 · no license
- [yhilpisch/dawp](https://github.com/yhilpisch/dawp) — Jupyter Notebooks and code for Derivatives Analytics with Python (Wiley Finance) by Yves Hilpisch. `Jupyter Notebook` · ⭐ 644 · forks 376 · updated 2021-02-22 · custom license
- [yhilpisch/aiif](https://github.com/yhilpisch/aiif) — Jupyter Notebooks and code for the book Artificial Intelligence in Finance (O'Reilly) by Yves Hilpisch. `Jupyter Notebook` · ⭐ 401 · forks 220 · updated 2024-01-14 · custom license
- [AliHabibnia/Algorithmic_Trading_with_Python](https://github.com/AliHabibnia/Algorithmic_Trading_with_Python) — This comprehensive, hands-on course provides a thorough exploration into the world of algorithmic trading, aimed at students, professionals, and enthusiasts with a basic understanding of Python… `Jupyter Notebook` · ⭐ 561 · forks 135 · updated 2026-02-23 · license MIT
- [s0ap/gs-quantitative-strategies-research-notes](https://github.com/s0ap/gs-quantitative-strategies-research-notes) — Collection of papers from the Goldman Sachs Quantitative Strategies Research Notes series (published in the '90s) `N/A` · ⭐ 469 · forks 96 · updated 2025-11-17 · no license
- [industry-report/huatai-finengi-report](https://github.com/industry-report/huatai-finengi-report) — 华泰金工研究报告 `N/A` · ⭐ 361 · forks 86 · updated 2023-02-28 · no license
- [MarcosCarreira/DermanPapers](https://github.com/MarcosCarreira/DermanPapers) — Notebooks that replicate original quantitative finance papers from Emanuel Derman `Jupyter Notebook` · ⭐ 529 · forks 75 · updated 2017-10-21 · no license
- [LinkedInLearning/practical-python-for-algorithmic-trading-4403633](https://github.com/LinkedInLearning/practical-python-for-algorithmic-trading-4403633) — This is a repository for the LinkedIn Learning course Practical Python for Algorithmic Trading `Jupyter Notebook` · ⭐ 99 · forks 154 · updated 2025-08-01 · custom license
- [tradingeconomics/notebooks](https://github.com/tradingeconomics/notebooks) — Trading Economics Python Jupyter Notebooks showcase how everyone can make insights and data science. `Jupyter Notebook` · ⭐ 138 · forks 44 · updated 2026-04-24 · no license
- [MarchesiQuant/Quantitative-Finance-Course](https://github.com/MarchesiQuant/Quantitative-Finance-Course) — This course is designed to provide a clear, intuitive, and practical introduction to the core mathematical concepts and pricing techniques used in quantitative finance. `N/A` · ⭐ 147 · forks 19 · updated 2026-10-19 · no license
- [sattarov/FinDiff](https://github.com/sattarov/FinDiff) — Implementation of the paper: "FinDiff: Diffusion Models for Financial Tabular Data Generation" `Python` · ⭐ 38 · forks 5 · updated 2026-06-28 · license MIT
- [ilchen/US_Economic_Data_Analysis](https://github.com/ilchen/US_Economic_Data_Analysis) — Jupyter notebooks for analysis of US federal debt, tax revenues, GDP, budget deficit, evolution of yields on treasury borrowings, treasury yield curves and inflation expectations, unemployment and… `Jupyter Notebook` · ⭐ 92 · forks 27 · updated 2026-12-29 · license GPL-3.0

### Quantum Finance

- [MonitSharma/Quantum-Finance-and-Numerical-Methods](https://github.com/MonitSharma/Quantum-Finance-and-Numerical-Methods) — A Repository for all the resources to learn finance through Python `Jupyter Notebook` · ⭐ 55 · forks 9 · updated 2026-08-12 · no license
- [JackJacquier/QuantumComputing](https://github.com/JackJacquier/QuantumComputing) — Quantum Computing for Finance `Jupyter Notebook` · ⭐ 20 · forks 11 · updated 2026-04-15 · no license
- [JarvisLee0423/Chaotic-Quantum-Finance-Trading-System](https://github.com/JarvisLee0423/Chaotic-Quantum-Finance-Trading-System) — 【Soft Computing 2023】Chaotic Quantum Finance Trading System `MQL4` · ⭐ 22 · forks 6 · updated 2025-07-26 · license Apache-2.0
- [siyuan-bruce/Quantum-Finance](https://github.com/siyuan-bruce/Quantum-Finance) — This repository is a collection of papers on quantum finance. `N/A` · ⭐ 40 · forks 6 · updated 2023-05-05 · no license

### Source Lists

- [wilsonfreitas/awesome-quant](https://github.com/wilsonfreitas/awesome-quant) — A curated list of insanely awesome libraries, packages and resources for Quants (Quantitative Finance) `Python` · ⭐ 32,004 · forks 4,778 · updated 2027-01-01 · no license
- [paperswithbacktest/awesome-systematic-trading](https://github.com/paperswithbacktest/awesome-systematic-trading) — A curated list of awesome libraries, packages, strategies, books, blogs, tutorials for systematic trading. `Python` · ⭐ 16,831 · forks 2,070 · updated 2026-12-31 · no license
- [je-suis-tm/quant-trading](https://github.com/je-suis-tm/quant-trading) — Python quantitative trading strategies including VIX Calculator, Pattern Recognition, Commodity Trading Advisor, Monte Carlo, Options Straddle, Shooting Star, London Breakout, Heikin-Ashi, Pair… `Python` · ⭐ 11,553 · forks 2,012 · updated 2026-06-20 · license Apache-2.0
- [firmai/financial-machine-learning](https://github.com/firmai/financial-machine-learning) — A curated list of practical financial machine learning tools and applications. `Python` · ⭐ 8,881 · forks 1,411 · updated 2025-01-03 · no license
- [georgezouq/awesome-ai-in-finance](https://github.com/georgezouq/awesome-ai-in-finance) — A curated list of awesome LLMs & deep learning strategies & tools in financial market. `N/A` · ⭐ 6,871 · forks 1,099 · updated 2026-11-12 · license CC0-1.0
- [thuquant/awesome-quant](https://github.com/thuquant/awesome-quant) — 中国的Quant相关资源索引 `N/A` · ⭐ 5,794 · forks 1,157 · updated 2026-12-28 · license MIT
- [wangzhe3224/awesome-systematic-trading](https://github.com/wangzhe3224/awesome-systematic-trading) — A curated list of insanely awesome libraries, packages and resources for systematic trading. Crypto, Stock, Futures, Options, CFDs, FX, and more \| 量化交易 \| 量化投资 `HTML` · ⭐ 5,599 · forks 927 · updated 2026-12-19 · license MIT
- [grananqvist/Awesome-Quant-Machine-Learning-Trading](https://github.com/grananqvist/Awesome-Quant-Machine-Learning-Trading) — Quant/Algorithm trading resources with an emphasis on Machine Learning `N/A` · ⭐ 4,198 · forks 717 · updated 2025-05-21 · no license
- [botcrypto-io/awesome-crypto-trading-bots](https://github.com/botcrypto-io/awesome-crypto-trading-bots) — Awesome crypto trading bots `N/A` · ⭐ 2,583 · forks 431 · updated 2026-08-10 · license CC0-1.0
- [OffcierCia/ultimate-defi-research-base](https://github.com/OffcierCia/ultimate-defi-research-base) — Here we collect and discuss the best DeFI & Blockchain researches and tools. Feel free to DM me on Twitter or open pool request. `N/A` · ⭐ 2,237 · forks 260 · updated 2026-03-14 · custom license
- [cbailes/awesome-deep-trading](https://github.com/cbailes/awesome-deep-trading) — List of awesome resources for machine learning-based algorithmic trading `N/A` · ⭐ 2,081 · forks 362 · updated 2023-08-08 · license MIT
- [0voice/Awesome-QuantDev-Learn](https://github.com/0voice/Awesome-QuantDev-Learn) — 本仓库面向所有对量化分析或开发感兴趣的量化交易从业者，提供系统性学习量化开发的技术路线，从数据获取、策略开发、回测系统到实盘部署。 `N/A` · ⭐ 1,272 · forks 172 · updated 2025-07-04 · custom license
- [SoYuCry/awesome-quant-interview](https://github.com/SoYuCry/awesome-quant-interview) — 量化金融八股文 \| 55道高频考点 × 详细解答 \| 数学统计 · Python/C++ · 因子与Alpha策略 · 机器学习/深度学习 \| 面试 + 学习两用指南 `N/A` · ⭐ 965 · forks 113 · updated 2026-11-22 · license MIT
- [akfamily/akhub](https://github.com/akfamily/akhub) — AKHub：金融与经济数据工具、数据源、量化投研框架和学习资源合集 \| A curated hub of financial data tools, data sources, quant research frameworks and learning resources `N/A` · ⭐ 741 · forks 99 · updated 2026-12-31 · license MIT
- [leoncuhk/awesome-quant-ai](https://github.com/leoncuhk/awesome-quant-ai) — A curated list of awesome resources for quantitative investment and trading strategies focusing on artificial intelligence and machine learning applications in finance. `Jupyter Notebook` · ⭐ 714 · forks 185 · updated 2026-11-15 · license Apache-2.0
- [PFund-Software-Ltd/pytrade.org](https://github.com/PFund-Software-Ltd/pytrade.org) — Curated list of Python libraries and free tutorials for AI and algorithmic trading `Python` · ⭐ 241 · forks 32 · updated 2026-12-30 · license MIT
- [goex-top/awesome-go-quant](https://github.com/goex-top/awesome-go-quant) — A curated list of insanely awesome libraries for golang, packages and resources for Quants (Quantitative Finance) `N/A` · ⭐ 286 · forks 33 · updated 2026-10-28 · no license
- [Tom-roujiang/Awesome-LLM-Quantitative-Trading-Papers](https://github.com/Tom-roujiang/Awesome-LLM-Quantitative-Trading-Papers) — A curated collection of papers focusing on LLM-based quantitative trading. `N/A` · ⭐ 268 · forks 34 · updated 2026-07-24 · custom license
- [vibeyclaw/awesome-sec-filings](https://github.com/vibeyclaw/awesome-sec-filings) — A curated list of tools, data sources, libraries, and resources for working with SEC filings (13F, 10-K, 10-Q, 8-K) `N/A` · ⭐ 42 · forks 56 · updated 2026-07-04 · no license
- [learn-crypto-trading/learn-crypto-trading.github.io](https://github.com/learn-crypto-trading/learn-crypto-trading.github.io) — valuable sources for TA, FA, Algorithmic \ Quant Trading `JavaScript` · ⭐ 229 · forks 47 · updated 2023-04-12 · license CC0-1.0
- [mrtnrocks/awesome-developer-finance](https://github.com/mrtnrocks/awesome-developer-finance) — A curated list of awesome OSS, programmable APIs, and autonomous AI agents for developers in finance. `N/A` · ⭐ 19 · forks 54 · updated 2026-11-15 · no license
- [mourarthur/awesome-credit-modeling](https://github.com/mourarthur/awesome-credit-modeling) — A collection of awesome papers, articles and various resources on credit and credit risk modeling `N/A` · ⭐ 182 · forks 28 · updated 2024-02-01 · license CC0-1.0
- [LabinatorSolutions/awesome-institutional-trading](https://github.com/LabinatorSolutions/awesome-institutional-trading) — The ultimate collection of institutional trading resources: order flow, market microstructure, options GEX, and algorithmic frameworks. `N/A` · ⭐ 50 · forks 23 · updated 2026-09-24 · license CC-BY-4.0
- [staskh/awesome-math-and-trading](https://github.com/staskh/awesome-math-and-trading) — Curated list of mathematics, probability, ML, and quantitative trading resources for quants and algorithmic traders. `N/A` · ⭐ 24 · forks 8 · updated 2026-10-22 · license MIT
- [The-Swarm-Corporation/awesome-financial-agents](https://github.com/The-Swarm-Corporation/awesome-financial-agents) — An awesome list of agents specialized for financial data analysis `N/A` · ⭐ 23 · forks 6 · updated 2024-10-16 · license MIT
- [zhanghaitao1/awesome-quant-papers](https://github.com/zhanghaitao1/awesome-quant-papers) — This repository hosts my reading notes for academic papers. `N/A` · ⭐ 118 · forks 29 · updated 2021-07-26 · no license
- [dMLTquant/dMLTresearch](https://github.com/dMLTquant/dMLTresearch) — Beginner friendly guide into the world of investing, quant data analysis and algorithmic trading. `Python` · ⭐ 42 · forks 10 · updated 2023-08-05 · license MIT
- [rchardzhu/awesome-quant-cn](https://github.com/rchardzhu/awesome-quant-cn) — awesome quant中文版 `N/A` · ⭐ 94 · forks 12 · updated 2022-06-18 · license Apache-2.0
- [sia-zhang/awesome-quant](https://github.com/sia-zhang/awesome-quant) — a list of deep learning model on financial data `N/A` · ⭐ 10 · forks 2 · updated 2021-01-29 · no license

## Contribution Guidelines

Pull requests are welcome. This README is generated: a daily job rewrites it, so edits to it are lost. To add a repo, or move one to another section, add or change its entry in [data/curated_mappings.json](data/curated_mappings.json). [CONTRIBUTING.md](CONTRIBUTING.md) says what an entry needs, and which files not to edit.

Good additions should be:

- relevant to quantitative research, trading research, or market structure
- useful for research, reproducibility, education, or infrastructure
- documented well enough for others to evaluate
- actively maintained or historically important

Please avoid pure signal-selling projects, generic trading bots, or low-quality forks.

## Disclaimer

This repository is for research and education only. Nothing here is financial advice.

## License

This list, and everything else in the repository outside `scripts/`, is dedicated to the public domain under [CC0-1.0](LICENSE). The descriptions in the list and its data are quoted from the repos, papers, models and datasets they describe, and belong to their authors. The code in `scripts/` is under the [MIT License](scripts/LICENSE).

---

Last auto-generated: 2027-01-01 09:51 UTC
