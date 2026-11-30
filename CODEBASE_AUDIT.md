# ORDERBLOCK — COMPLETE CODEBASE AUDIT REPORT

**Date**: November 30, 2026  
**Auditor**: Principal Quantitative Systems Architect  
**Repository**: [https://github.com/SrihanReddy06/OrderBlock](https://github.com/SrihanReddy06/OrderBlock)  
**Scope**: Full end-to-end audit across backend microservices, quantitative engines, financial solvers, API routes, database schemas, test harnesses, and frontend Next.js components.

---

## 1. Architectural Overview & System Health

OrderBlock is designed as an institutional Order Block trading terminal and personal intraday trade advisor for the Indian equity market (NSE). The application architecture encompasses:
1. **Market Data Subsystem**: Fast WebSocket tick feed handler, candle aggregation (1m, 5m), historical archive loader, and live Yahoo Finance / Upstox synchronization.
2. **Quantitative Engine**: Smart money structure detection (Swings, Breaks of Structure, Fair Value Gaps, Order Blocks), directional excursion and asymmetry ratios, and market rankings.
3. **Financial Subsystem**: Brokerage pricing and statutory Indian taxation engine (Groww, Zerodha, Upstox, Dhan) and whole-share position sizer (`CapitalSolver`).
4. **Strategy & Backtesting**: Strategy registry with 6 core strategies, walk-forward validation matrix, and backtest storage.
5. **Advisory & Execution**: Personal Intraday Trade Advisor, Live Monitor, and Trading Journal.
6. **Frontend**: Next.js 14 App Router, Tailwind CSS, Lucide icons, and Canvas-based trajectory visualizers.

---

## 2. In-Depth Module Audits

### 2.1 Quantitative & Order Block Engine (`backend/app/services/quant/`)

- **`order_block.py`**:
  - *Causal Invariance Defect*: `compute_atr_14()` takes the entire candle list rather than slicing up to `eval_idx`. While Swing Points use 2 completed confirmation bars (`i <= len(candles) - 3`), displacement validation at index `i` is influenced by subsequent bars.
  - *Zone Expiration Defect*: Order Block zones do not currently have a session-based or bar-based expiration timestamp, allowing stale demand zones to persist indefinitely.
  - *Live Invalidation*: `evaluate_live_price()` properly checks live ticks against invalidation boundaries ($SL$), which prevents phantom trades after a zone is breached.
- **`excursion.py`**:
  - Correctly measures movement strictly from session open: $Up = \max(0, High - Open)$, $Down = \max(0, Open - Low)$.
  - Correctly calculates genuine percentage change from previous day's close.
  - Correctly handles the 2:1 asymmetry hurdle with "ONE-SIDED EXPANSION" when opposite movement is zero.
- **`ranking.py`**:
  - Correctly aggregates directional excursion and strength scores across the universe.
  - Lacks explicit data freshness verification flags per stock.

### 2.2 Financial Computation Engine (`backend/app/services/advisor/`)

- **`fee_engine.py`**:
  - *Broker Configurations*: Accurately models official Groww, Zerodha, Upstox, and Dhan pricing schedules.
  - *Statutory Taxes*: Correctly separates buy-leg Stamp Duty (0.003%) from sell-leg STT (0.025%), applies 18% GST to brokerage and exchange charges, and computes SEBI turnover fee and NSE IPFT.
  - *Arithmetic*: Uses standard Python IEEE 754 floats. While accurate for rough checks, high-precision financial engines should use `Decimal` or integer minor units to guarantee sub-paise accuracy.
  - *Break-Even Calculation*: Implements iterative tick-aligned search (`calculate_break_even_price()`), but lacks a closed-form analytical bound.
- **`capital_solver.py`**:
  - Enforces dual hard constraints:
    $$\text{Capital Constraint: } Q \cdot (P_{entry} + \text{Slip}) + \text{BuyCharges}(Q) \le \text{AvailableCapital}$$
    $$\text{Risk Constraint: } Q \cdot (P_{entry} - P_{sl}) + \text{BuyCharges}(Q) + \text{SellCharges}_{sl}(Q) + 2 \cdot \text{Slip} \cdot Q \le \text{RiskBudget}$$
  - Correctly calculates integer whole-shares ($Q \in \mathbb{Z}^+$, $Q \ge 1$).
  - Correctly checks net potential profit $> 0$ after fees and net $R:R \ge \text{MinNetRR}$.

### 2.3 Strategy Engine & Backtester (`backend/app/services/quant/strategies/`)

- **`engine.py`**:
  - *P0 Look-Ahead Bias*: Session high and session low across the whole trading day are passed into `_detect_strategy_signals()`, leaking future daily extreme prices into intraday 5m decisions.
  - *P0 Lack of Portfolio Accounting*: The backtest engine iterates through one symbol at a time across all dates, sizing each trade against the full account capital. If two stocks trigger on the same date at 10:00 AM, both use the starting capital independently, with no global cash balance, margin reservation, or exposure tracking.
  - *P0 Strategy Implementation Divergence*: `_detect_strategy_signals()` in `engine.py` contains simplified heuristics that completely bypass the official `order_block.py` and `liquidity.py` logic used by the Live Trade Advisor.
  - *P0 Risk Override*: Overrides the user's risk percentage with an artificial floor of ₹25 or ₹50.
  - *P0 Double Slippage*: Deducts slippage on entry and exit prices during gross PnL calculation, and then adds slippage again to total charges.

### 2.4 Market Data Subsystem (`backend/app/services/market_data/`)

- **`live_sync.py`**:
  - Successfully fetches genuine exchange quotes and completed 5m bars for 218 NSE equities.
  - Correctly sets previous close, high, low, and volume.
  - Needs explicit data quality state tracking (`VALID`, `STALE`, `INCOMPLETE`, `INVALID`).
- **`session_calendar.py`**:
  - Implements authentic Indian Standard Time (UTC+5:30) conversion and NSE holiday calendar.
  - Contains a hardcoded date bypass (`date_str != "2026-11-24"`) that should be refactored into a clean environment flag.

### 2.5 Trading Journal & Persistence (`backend/app/api/v1/journal.py`)

- **`journal.py`**:
  - *P0 Data Fabrication*: `_load_journal()` seeds 5 synthetic winning trades if the journal file is empty. An empty journal must remain empty.

---

## 3. Technology Stack & Design Alignment

- **Backend**: FastAPI, SQLAlchemy (SQLite/PostgreSQL), Pydantic v2, Uvicorn. Clean, modular, and fast.
- **Frontend**: Next.js 14, Tailwind CSS, TypeScript. Clean institutional dark theme. Responsive and functional.
- **Preservation Principle**: The existing technology stack and visual styling are solid and will be strictly preserved while reconstructing the underlying quantitative, financial, and event-driven architecture.
