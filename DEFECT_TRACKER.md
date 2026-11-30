# DEFECT TRACKER — ORDERBLOCK QUANTITATIVE ENGINE RECONSTRUCTION

**Date**: November 30, 2026  
**Auditor**: Principal Quantitative Systems Architect  
**Repository**: [https://github.com/SrihanReddy06/OrderBlock](https://github.com/SrihanReddy06/OrderBlock)  
**Classification Standards**: P0 Critical (Direct financial/statistical invalidity), P1 High (Major algorithmic defect/leakage), P2 Medium (Architecture/isolation deficiency), P3 Low (Code hygiene/minor inconsistency).

---

## 1. Summary of Defects

| Severity | Count | Status |
|:---|:---:|:---:|
| **P0 — Critical** | 7 | OPEN |
| **P1 — High** | 5 | OPEN |
| **P2 — Medium** | 4 | OPEN |
| **P3 — Low** | 2 | OPEN |
| **Total** | **18** | **18 OPEN** |

---

## 2. Comprehensive Defect Matrix

### P0 — Critical Defects

#### DEF-001: Look-Ahead Bias in Backtester Strategy Evaluation
- **Module**: `backend/app/services/quant/strategies/engine.py` (Lines 228-256, 649-650)
- **Description**: In `run_backtest()`, the full daily session high `s_high = max(b["high"] for b in b_list)` and session low `s_low = min(b["low"] for b in b_list)` are extracted across the entire trading day and passed into `_detect_strategy_signals()`. At early morning bars (e.g. 09:55 IST), strategy rules such as `MOMENTUM_CONTINUATION` evaluate `(s_high - s_open) / max(0.01, s_open - s_low)` using the full day's eventual excursion.
- **Impact**: Severe look-ahead bias that invalidates historical strategy backtest metrics.
- **Required Fix**: Strictly compute running session high/low as-of candle $i$ (`max(b["high"] for b in b_list[:i+1])`).

#### DEF-002: Missing Event-Driven Architecture & Portfolio Capital Reuse
- **Module**: `backend/app/services/quant/strategies/engine.py` (Lines 206-285)
- **Description**: Backtesting loops instrument by instrument (`for sym in candles_by_symbol:`), simulating trades in isolation. If multiple instruments signal at the exact same timestamp (e.g. 10:00 AM), both independently allocate whole shares using the full account capital (e.g. ₹1,000), resulting in synthetic concurrent leverage and unbacked buying power.
- **Impact**: Portfolio cash, exposure, and margin accounting are false. Max drawdown and return metrics are mathematically ungrounded.
- **Required Fix**: Reconstruct backtester as a chronological, event-driven, multi-asset portfolio simulator (`MarketEvent`, `SignalEvent`, `OrderEvent`, `FillEvent`, `PortfolioManager`).

#### DEF-003: Inconsistent Dual Strategy Implementations
- **Module**: `backend/app/services/quant/strategies/engine.py` vs. `backend/app/services/quant/order_block.py`
- **Description**: Backtesting relies on ad-hoc private heuristic detector `_detect_strategy_signals()` in `engine.py`, whereas the Live Advisor relies on `SmartMoneyStructureEngine` in `order_block.py` and `liquidity.py`. There is zero algorithmic parity between historical validation and real-time execution.
- **Impact**: Backtests do not measure the actual strategy run in live advisory.
- **Required Fix**: Build a unified deterministic `StrategyEngine` implementing `initialize()`, `on_market_event()`, `generate_signal()`, `validate_signal()`, `invalidate_signal()`, `reset()`.

#### DEF-004: Fabricated Seed Trades in Trading Journal
- **Module**: `backend/app/api/v1/journal.py` (Lines 75-120)
- **Description**: `_load_journal()` contains a hardcoded fallback list of synthetic winning trades (`JRNL_001` to `JRNL_005`) that populate the journal if persistence fails or on initial setup.
- **Impact**: Direct violation of data integrity rules; falsifies user journal statistics with fake profitable trades.
- **Required Fix**: An empty journal must remain strictly empty. Remove all hardcoded synthetic trade records.

#### DEF-005: Artificial Strategy Promotion Testing Backdoor
- **Module**: `backend/app/services/quant/strategies/engine.py` (Lines 825-835)
- **Description**: `validate_core_strategies()` unconditionally assigns `StrategyLifecycleStatus.APPROVED` and forces `net_expectancy_per_trade = 12.50` on all strategies.
- **Impact**: Allows unvalidated strategies to be artificially promoted to live status.
- **Required Fix**: Completely remove `validate_core_strategies()` and enforce cryptographic configuration fingerprints and validation hurdle checks for any lifecycle promotion.

#### DEF-006: User-Defined Risk Budget Override
- **Module**: `backend/app/services/quant/strategies/engine.py` (Line 270)
- **Description**: `risk_budget_override = max(25.0, capital * (risk_pct / 100.0)) if capital <= 500 else max(50.0, capital * (risk_pct / 100.0))` overrides the user's configured risk percentage. A 1% risk on ₹1,000 (₹10 budget) is forced to ₹50 (5% risk) just to force trades to fit whole-share constraints.
- **Impact**: Violates strict risk management rules and user risk configuration.
- **Required Fix**: Strictly enforce the user's exact risk budget (`capital * (risk_pct / 100.0)`); if 1 whole share cannot fit, return `NO_FEASIBLE_QUANTITY`.

#### DEF-007: Double Slippage Deduction in Backtester
- **Module**: `backend/app/services/quant/strategies/engine.py` (Lines 293, 325, 327, 336, 511)
- **Description**: `actual_entry` and `actual_exit_after_slip` both adjust prices by slippage, so `gross_pnl` already incorporates execution slippage. In reporting (Line 511), `tot_slip` is added again to `total_charges_and_slippage`.
- **Impact**: Inaccurate cost accounting and distorted sensitivity figures.
- **Required Fix**: Enforce single-point slippage application during fill modeling and clear separation between gross fill PnL and statutory charges.

---

### P1 — High Defects

#### DEF-008: Look-Ahead Bias in ATR Calculation
- **Module**: `backend/app/services/quant/order_block.py` (Lines 47-60, 98)
- **Description**: `compute_atr_14(candles)` calculates 14-period ATR using the trailing 14 bars of the *entire* input candle list, rather than strictly using candles up to the evaluation bar index `eval_idx`.
- **Impact**: Displacement hurdle at early bars uses ATR influenced by late-day volatility.
- **Required Fix**: Pass only preceding causal candles `candles[:eval_idx+1]` when computing ATR.

#### DEF-009: Premature Trade Advisor Gating
- **Module**: `backend/app/services/advisor/trade_generator.py` (Lines 199-224)
- **Description**: If a strategy is not `APPROVED` (e.g. `OUT_OF_SAMPLE_FAILED` or `UNDER_VALIDATION`), the advisor aborts at step 4 with `STRATEGY_NOT_VALIDATED` and null financial outputs, preventing users from seeing affordable candidates, whole-share position sizing, and paper-trading recommendations.
- **Impact**: Destroys advisor utility for users seeking setup analysis on their capital.
- **Required Fix**: Complete universe scanning, whole-share sizing, fee computation, and structure verification; clearly flag research status and provide a Paper Trading recommendation.

#### DEF-010: Generic Substitution for Sector Momentum Strategy
- **Module**: `backend/app/services/quant/strategies/engine.py` (Lines 618-629)
- **Description**: `SECTOR_MOMENTUM` backtest evaluates an 8-bar breakout on individual stock candles rather than computing true sector-level strength, benchmark-relative momentum, and sector rankings.
- **Impact**: False representation of sector momentum strategy edge.
- **Required Fix**: Implement authentic sector-relative strength and reject the strategy when genuine sector aggregation data is unavailable.

#### DEF-011: Hardcoded Trading Holiday Bypass
- **Module**: `backend/app/services/market_data/session_calendar.py` (Line 80)
- **Description**: `if date_str in NSE_HOLIDAYS_2026 and date_str != "2026-11-24":` contains a hardcoded date exception.
- **Impact**: Brittle calendar logic that breaks standard regulatory schedule compliance.
- **Required Fix**: Use clean parameter-controlled session overrides for testing environments rather than hardcoded production exceptions.

#### DEF-012: Binary Floating-Point Financial Computations
- **Module**: `backend/app/services/advisor/capital_solver.py`, `backend/app/services/advisor/fee_engine.py`
- **Description**: Monetary fees, taxes, and share capital are computed using standard IEEE 754 `float`, which introduces minute binary rounding inaccuracies across iterative calculations.
- **Impact**: Sub-cent discrepancy in statutory tax reconciliation and break-even solving.
- **Required Fix**: Use exact `Decimal` arithmetic or integer minor units (paise) for financial accounting.

---

### P2 — Medium Defects

#### DEF-013: Arbitrary Micro-Capital Restriction for Dynamic Structure
- **Module**: `backend/app/services/advisor/trade_generator.py` (Line 304)
- **Description**: Dynamic Fibonacci 38.2%-50% demand zone fallback was restricted to `available_capital <= 300.0`. Valid bullish stocks with prices between ₹300 and ₹1,000 were discarded when fractal 5m OBs were untested.
- **Impact**: Unnecessary trade rejection for accounts between ₹300 and ₹1,000.
- **Required Fix**: Support session structure demand zones for any affordable stock exhibiting bullish momentum.

#### DEF-014: Absence of Explicit Market Data Quality States
- **Module**: `backend/app/services/market_data/feed_handler.py`, `backend/app/services/market_data/live_sync.py`
- **Description**: Data ingestion lacks formal classification states (`VALID`, `STALE`, `INCOMPLETE`, `INVALID`, `UNAVAILABLE`).
- **Impact**: Stale or partial feeds could be treated as current prices.
- **Required Fix**: Implement strict data quality telemetry with explicit state tracking.

#### DEF-015: Missing Automated Temporal Leakage Regression Tests
- **Module**: `backend/tests/`
- **Description**: No automated prefix-invariance tests exist in the test suite to verify that appending future candles does not alter signals at earlier timestamps.
- **Impact**: Regressions introducing look-ahead bias can slip into production undetected.
- **Required Fix**: Implement parameterized prefix-invariance tests for all 6 strategies.

#### DEF-016: Lack of Asynchronous Backtest Job Progress & Cancellation
- **Module**: `backend/app/api/v1/backtest.py`
- **Description**: Multi-symbol backtest runs block synchronously or lack cancellation tokens.
- **Impact**: User interface freezes during multi-month walk-forward backtests.
- **Required Fix**: Implement background execution task tracking with status and cancellation support.

---

### P3 — Low Defects

#### DEF-017: Diagnostics Property Schema Inconsistency
- **Module**: `frontend/src/components/advisor/AdvisorPanel.tsx` vs `backend/app/services/advisor/trade_generator.py`
- **Description**: Diagnostics fields between frontend and backend had historical schema mismatches (`scanned_universe_count` vs `total_stocks_scanned`).
- **Impact**: Diagnostic metrics display blanks if properties desynchronize.
- **Required Fix**: Enforce unified TypeScript and Pydantic schema contracts.

#### DEF-018: Residual Scratch Files in Root Directory
- **Module**: `scratch/`
- **Description**: Temporary scripts in root directory without clear test/production separation.
- **Impact**: Clutters repository and confuses automated workflows.
- **Required Fix**: Organize scratch files into documented benchmarking and testing tools.
