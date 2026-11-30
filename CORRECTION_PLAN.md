# ORDERBLOCK — QUANTITATIVE RECONSTRUCTION PLAN

**Date**: November 30, 2026  
**Status**: ACTIVE EXECUTION  
**Branch**: `main` (backed up on `backup-pre-reconstruction`)  
**Objective**: Comprehensive architectural reconstruction into a mathematically verified, causal, event-driven, statistically defensible trading platform.

---

## 1. Execution Roadmap by Milestone

```
[Milestone 0: Baseline & Audit] --> [Milestone 1 & 2: Data Integrity & Lookahead Elimination]
                                                  |
[Milestone 5 & 6: Unified Strategy & Selection] <-- [Milestone 3 & 4: Event-Driven Backtester & Exact Sizing]
                 |
[Milestone 7 & 8: Statistical Validation & Lifecycle] --> [Milestone 9 & 10: Architecture & Frontend]
                                                                      |
                                                         [Milestone 11-13: Testing & Reports]
```

---

## 2. Milestone Action Plans

### Milestone 1 & 2: Market Data Integrity & Zero Look-Ahead Bias
1. **Explicit Data States**:
   - Define enum `DataQualityState`: `VALID`, `STALE`, `INCOMPLETE`, `INVALID`, `UNAVAILABLE`.
   - Add data quality checks in candle aggregators and live sync (OHLC integrity, $H \ge \max(O, C)$, $L \le \min(O, C)$, volume $\ge 0$).
2. **Eliminate All Look-Ahead Bias**:
   - In `order_block.py`: Modify `compute_atr_14()` to strictly accept preceding causal candles up to current evaluation bar.
   - In `excursion.py` and `ranking.py`: Calculate running session high/low strictly as of timestamp $T$.
   - In `session_calendar.py`: Remove hardcoded `"2026-11-24"` bypass. Use explicit test override parameters.
3. **Prefix-Invariance Test Harness**:
   - Create automated test verifying that for any candle sequence $C_0 \dots C_T$, appending future bars $C_{T+1} \dots C_{T+N}$ produces strictly identical signals at or before $T$.

### Milestone 3 & 4: Event-Driven Backtesting & Exact Financial Sizing
1. **Reconstruct Chronological Event-Driven Engine**:
   - Implement `MarketEvent`, `SignalEvent`, `OrderEvent`, `FillEvent`.
   - Implement `PortfolioManager`: Tracks initial capital, cash balance, reserved capital, buying power, concurrent positions, equity curve, and realized/unrealized P&L.
   - Process events across all universe symbols chronologically in timestamp order.
2. **Realistic Execution Modeling**:
   - Tick-size alignment ($0.05).
   - Single-point slippage (applied once per executed fill).
   - Conservative dual-touch conflict resolution (when candle touches both TP and SL, SL is assumed hit).
   - Strict enforcement of user risk percentage without artificial floors.
3. **Financial Precision Engine**:
   - Update `fee_engine.py` and `capital_solver.py` with exact decimal/sub-paise precision.
   - Verified iterative break-even solver.

### Milestone 5 & 6: Unified Strategy & Stock Selection Engine
1. **Deterministic Strategy Engine Interface**:
   - Unified interface: `initialize()`, `on_market_event()`, `generate_signal()`, `validate_signal()`, `invalidate_signal()`, `reset()`.
   - Implement all 6 strategies with identical logic for Backtesting, Paper Trading, and Live Advisor:
     1. `OB_RETEST`: Causal order blocks with confirmed displacement and retest.
     2. `LIQUIDITY_SWEEP`: Prior low/high sweep and reclaim.
     3. `ORB`: 15-minute opening range breakout.
     4. `VWAP_PULLBACK`: Volume-weighted session VWAP pullback.
     5. `SECTOR_MOMENTUM`: True sector-level strength & relative momentum.
     6. `MOMENTUM_CONTINUATION`: Intraday causal expansion flag.
2. **Stock Selection Engine**:
   - Rank candidate stocks using authentic metrics: structural edge, relative volume, liquidity, spread, transaction costs.
   - Return clean `NO_TRADE` with explicit rejection diagnostics when no edge exists.

### Milestone 7 & 8: Statistical Validation & Environment Isolation
1. **Performance Analytics Engine**:
   - Chronological mark-to-market equity curve.
   - Mathematically verified Sharpe, Sortino, Calmar, Max Drawdown, Net Expectancy, and Net Profit Factor.
   - Wilson 95% confidence intervals and Monte Carlo / bootstrap simulations.
2. **Strict Environment Isolation**:
   - Remove fake trade seeding in `journal.py`. An empty journal remains empty.
   - Environments: `LIVE`, `PAPER`, `BACKTEST`, `DEMO`, `TEST`.
   - Strategy Lifecycle: `DEVELOPMENT`, `UNDER_VALIDATION`, `VALIDATION_FAILED`, `PAPER_TRADING`, `APPROVAL_PENDING`, `APPROVED`, `SUSPENDED`, `RETIRED`.
   - Remove `validate_core_strategies()` backdoor.

### Milestone 9 & 10: Backend Architecture & Frontend Alignment
1. **Backend Robustness**:
   - Asynchronous backtest job management with task tracking and cancellation.
   - Thread-safe state isolation.
2. **Frontend Parity**:
   - Display genuine data freshness, strategy lifecycle status, and explicit rejection reasons.
   - Preserve existing dark-theme UI.

### Milestone 11, 12 & 13: Testing, Optimization & Deliverables
1. **Comprehensive Test Suite**:
   - Unit, financial reconciliation, prefix-invariance, temporal leakage, and portfolio accounting tests.
2. **Generate Final Artifacts**:
   - Complete technical specifications and validation reports.
