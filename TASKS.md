# OrderFlow Implementation Tasks & Execution Plan

---

### Phase 1: Project Foundation & Database Setup
- [x] Task 1.1: Initialize project directory layout (`backend/` and `frontend/`).
- [x] Task 1.2: Configure Python virtual environment, dependencies (`fastapi`, `uvicorn`, `sqlalchemy[asyncio]`, `asyncpg`, `aiosqlite`, `redis`, `pydantic-settings`, `numpy`, `pandas`, `pytest`).
- [x] Task 1.3: Configure frontend project (`next`, `typescript`, `tailwind`, `shadcn/ui`, `lucide-react`, `lightweight-charts`).
- [x] Task 1.4: Implement database configuration and SQLAlchemy async models:
  - `Instrument`, `HistoricalDaily`, `Candle1m`, `Candle5m`, `MarketRanking`, `OrderBlock`, `LiquidityLevel`, `AdvisorPlan`, `Trade`, `PaperAccount`.
- [x] Task 1.5: Set up multi-environment database fallback (PostgreSQL with async SQLite fallback for testing).
- [x] Task 1.6: Create initial migration scripts and database initialization seeders.
- [x] **Phase 1 Verification:** Run DB model instantiation test suite.

---

### Phase 2: Market Data Infrastructure
- [x] Task 2.1: Implement Upstox authentication and token manager.
- [x] Task 2.2: Implement dynamic NSE F&O instrument fetcher and cash equity mapper.
- [x] Task 2.3: Build real-time 1-minute and 5-minute candle aggregator with exchange timestamp synchronization.
- [x] Task 2.4: Implement Upstox WebSocket V3 streaming protocol client with auto-reconnect and exponential backoff.
- [x] Task 2.5: Implement Historical Daily bar loader to compute and freeze 35-session ($ADR_{50}$) baselines.
- [x] Task 2.6: Build deterministic historical replay and synthetic demo feed generator for offline development and testing.
- [x] **Phase 2 Verification:** Run aggregator tests verifying bar generation and synthetic replay accuracy.

---

### Phase 3: OrderBlock Quantitative Intelligence Algorithms
- [x] Task 3.1: Implement dominant excursion calculation ($E_{up}, E_{down}$) and 2:1 asymmetry dominance filter.
- [x] Task 3.2: Implement 60-second ranking engine producing Bullish Top 20 and Bearish Top 20 contender boards.
- [x] Task 3.3: Implement 3 Bullish Picks and 3 Bearish Picks selection with sector concentration and event risk exclusions.
- [x] Task 3.4: Implement Smart Money Structure detector on completed 5-minute bars (Swing Fractals with $N=2$).
- [x] Task 3.5: Implement Break of Structure (BoS), displacement evaluation, and Fair Value Gap (FVG) detection.
- [x] Task 3.6: Implement Bullish/Bearish Order Block zone creation, $Z$ level, and $S_1 / R_1$ invalidation tracking.
- [x] Task 3.7: Implement Liquidity target levels ($R_1-R_4, S_1-S_4$) and Gross Risk-to-Reward calculation.
- [x] Task 3.8: Implement official Groww brokerage and statutory Indian tax engine (STT, GST, Exchange charges, Stamp duty, SEBI, IPFT, ₹0.05 tick break-even).
- [x] **Phase 3 Verification:** Run Pytest unit tests for excursion, ranking, 5m OB zero look-ahead, and Groww fee math.

---

### Phase 4: Trading Terminal UI & Chart Popup
- [x] Task 4.1: Build Next.js dark/light theme shell with financial terminal header, live market clock, and breadth overview.
- [x] Task 4.2: Build Market X-Ray component (universe percentage distribution grid and advance/decline meters).
- [x] Task 4.3: Build Sector Flow component (sector participation cells, leading/lagging ranking).
- [x] Task 4.4: Build Bullish and Bearish Top 20 contender boards with real-time price updates and selection badges.
- [x] Task 4.5: Build 6 Selected Daily Picks spotlight cards.
- [x] Task 4.6: Implement TradingView Lightweight Charts integration with custom Order Block zone overlays and $Z, S, R$ lines.
- [x] Task 4.7: Build 10-Second Order Block inspection popup modal with sparklines, VWAP, and structure checklist.
- [x] **Phase 4 Verification:** Verify responsive layout and interactive chart rendering.

---

### Phase 5: Personal Intraday Trade Advisor Engine
- [x] Task 5.1: Build Capital Solver calculating whole shares $Q = \min(Q_{cap}, Q_{risk})$ under capital constraint (default ₹1,000).
- [x] Task 5.2: Integrate Groww fee calculation to evaluate exact Net Profit, Net SL Cost, and Net Risk-to-Reward ($Net\text{ }RR$).
- [x] Task 5.3: Implement deterministic `NO TRADE` handler with itemized reasons (capital too low, fee erosion, low net RR, session close).
- [x] Task 5.4: Implement Trade Advisor UI panel with capital input, broker selector, risk controls, and conditional trade plan card.
- [x] Task 5.5: Build alternative setups carousel for eligible secondary picks.
- [x] **Phase 5 Verification:** Test ₹1,000 capital scenario, ₹500 scenario, and rejection edge cases.

---

### Phase 6: Live Trade Monitoring & Performance Journal
- [x] Task 6.1: Implement Trade Lifecycle State Machine:
  - `SCANNING` $\to$ `WAITING_FOR_ENTRY` $\to$ `ENTRY_CONFIRMED` $\to$ `ACTIVE_TRADE` $\to$ `TARGET_REACHED` / `STOP_LOSS_REACHED` / `INVALIDATED` / `EXPIRED`.
- [x] Task 6.2: Build real-time alert dispatcher for entry triggers, target hits, and stop-loss breaches.
- [x] Task 6.3: Implement manual trade execution recorder distinguishing planned vs actual prices.
- [x] Task 6.4: Build Trading Journal interface: daily P&L calendar, win rate, equity curve, fees summary, and drawdown charts.
- [x] **Phase 6 Verification:** Run state transition tests and journal analytics calculation tests.

---

### Phase 7: Event-Driven Backtesting & Paper Trading
- [x] Task 7.1: Build event-driven historical replay engine testing historical strategy performance with realistic transaction costs.
- [x] Task 7.2: Implement out-of-sample statistical metrics (Profit Factor, Max Drawdown, Expectancy, Target Hit Rate).
- [x] Task 7.3: Implement simulated Paper Trading portfolio engine with configurable capital balances (₹500, ₹1,000, ₹5,000, ₹10,000).
- [x] Task 7.4: Build Paper Trading execution UI and balance dashboard.
- [x] **Phase 7 Verification:** Run backtest on historical sample data and verify paper trade execution ledger.

---

### Phase 8: Security, Documentation & Deployment
- [x] Task 8.1: Implement API credential sanitization and secure backend environment handling.
- [x] Task 8.2: Implement rate limiting and stale market data protection alerts.
- [x] Task 8.3: Write `docker-compose.yml`, Dockerfiles, `.env.example`, and end-to-end `README.md`.
- [x] Task 8.4: Execute complete end-to-end integration test suite.

---

### Phase 9: Comprehensive Codebase Audit & High-Density Visual Redesign
- [x] Task 9.1 (Priority 0 - Financial Math): Implement versioned Groww pricing (`GROWW_EQUITY_INTRADAY_2024_V1`), 0.1% rate capped at ₹20 with ₹5 min / 2.5% turnover cap, separate entry/exit legs, buy-side charges in capital, complete stop-loss costs (fees + slippage), exact whole-share integer optimization, and iterative ₹0.05 tick break-even solver.
- [x] Task 9.2 (Priority 1 - Quant Algorithms): Safe $\epsilon=0.05$ asymmetry denominator guard, circuit-clamped realistic demo price moves (10% limit + 15m pullback cycles), chronological multi-bar BoS detection without lookahead, and strictly ordered nullable liquidity levels ($Z < R_1 < R_2 < R_3 < R_4$).
- [x] Task 9.3 (Priority 2 - 3-Column Visual Redesign): Build full-screen high-density terminal with D3 Canvas Market Trajectory curves & neutral baseline (Left 40%), dense Analytical Ranking tiles with sparklines and OI badges (Middle 30%), and Spotlight Picks with mini candlestick charts and confirmed OB zones (Right 30%), retaining Table Inspection Mode as secondary toggle.
- [x] Task 9.4 (Priority 3 - Personal Trade Advisor): Verify ₹1,000 capital, whole-share sizing, net R:R $\ge 1.5$, and deterministic `NO TRADE` handler.
- [x] Task 9.5 (Priority 4 - Telemetry & Reliability): Build `MarketTelemetryManager` tracking feed health, coverage %, staleness thresholds, and live header status badges (`LIVE FEED`, `DEMO FEED`, `DATA STALE`, `MARKET CLOSED`, `DISCONNECTED`).
- [x] Task 9.6 (Priority 5 - Database Schema Expansion): Add `DailyADRSnapshot`, `HistoricalFeeConfiguration`, `BacktestRun`, and nullable levels on `LiquidityLevel`.
- [x] Task 9.7 (Priority 6 & 7 - Verification & Documentation): Expand pytest regression suite (26 passing tests), verify Next.js production build (`npm run build`), and generate `UI_SPECIFICATION.md`, `AUDIT_REPORT.md`, `IMPLEMENTATION_STATUS.md`, `BACKTEST_REPORT.md`, and `LIVE_DATA_SETUP.md`.

---

### Phase 10: V4 Product Functionality, Session Management & Environmental Isolation
- [x] Task 10.1: Implement strict environment isolation (`TEST`, `DEMO`, `BACKTEST`, `PAPER`, `LIVE`) across the trade lifecycle monitor and persistent journal.
- [x] Task 10.2: Implement test-data quarantine to exclude automated scenario verification records from real trading performance.
- [x] Task 10.3: Build authoritative NSE Market Session Calendar (`session_calendar.py`) enforcing 09:15 to 15:30 IST session rules and 14:45 IST intraday cutoff.
- [x] Task 10.4: Integrate Sector Flow drill-down classifying stock affordability and explicit rejection reasons.
- [x] Task 10.5: Build automated acceptance scenarios verifying beginner ₹1,000 capital, market deterioration rejection, and reboot persistence.

---

### Phase 11: V5 Rigorous Quantitative Strategy Validation & Historical Reproducibility
- [x] Task 11.1: Forensic audit of prior validation reports; revoked unsupported validation claims on $N=20-35$ trade samples.
- [x] Task 11.2: Download and archive 61,544 genuine 5m historical candles across 60 trading sessions for 14 NSE equities with SHA-256 cryptographic hashes (`dataset_manifest.json`).
- [x] Task 11.3: Implement `RealisticExecutionBacktester` with ₹0.05 tick size, 1-bar execution delay, 1-tick spread slippage, and conservative collision resolution (Stop-Loss hit first).
- [x] Task 11.4: Implement 70% In-Sample / 30% Out-of-Sample chronological walk-forward validation and Wilson score 95% confidence intervals.
- [x] Task 11.5: Execute 192-cell validation matrix (6 strategies $\times$ 8 capital tiers $\times$ 4 brokers), persisting runs and ledgers to disk (`MICRO_CAPITAL_PROFITABILITY.csv`).
- [x] Task 11.6: Implement 9-state Strategy Lifecycle Architecture (`UNTESTED`, `RESEARCH_IN_PROGRESS`, `INSUFFICIENT_DATA`, `PRELIMINARY_RESULTS`, `OUT_OF_SAMPLE_FAILED`, `PAPER_TESTING`, `APPROVED`, `SUSPENDED`, `RETIRED`).
- [x] Task 11.7: Gate Personal Trade Advisor to strictly require `APPROVED` strategy status before generating live client trade recommendations; return `STRATEGY_NOT_VALIDATED` otherwise.
- [x] Task 11.8: Upgrade Strategy Lab UI (`BacktestView.tsx`) with lifecycle status badges, out-of-sample metrics, rejection diagnostics, interactive trade ledgers, and CLI reproducibility commands.
- [x] Task 11.9: Generate authoritative quantitative deliverables:
  - `VERIFIED_BACKTEST_RUNS.md`
  - `DATASET_PROVENANCE.md`
  - `WALK_FORWARD_VALIDATION.md`
  - `MICRO_CAPITAL_PROFITABILITY.csv`
  - `STRATEGY_APPROVAL_MATRIX.md`
  - `EXECUTION_COST_SENSITIVITY.md`
  - `STATISTICAL_VALIDATION_REPORT.md`
- [x] Task 11.10: Achieve 100% pytest pass rate (35 passed out of 35 tests) and verified Next.js production build.
