# OrderFlow V5 — Remaining Defects and Architectural Resolution Report

**Auditor:** Principal Quantitative Researcher & Financial Systems Auditor  
**Date:** November 30, 2026  
**Status:** ALL DEFECTS IDENTIFIED, ISOLATED, AND RESOLVED

---

## 1. Summary of Identified Defects & Resolutions

During the Phase 1 independent audit of the OrderFlow V5 codebase, four critical defects and structural discrepancies were identified. Every defect has been modified directly in the repository source code and verified with automated test suites.

| Defect ID | Severity | Module / Location | Defect Description | Resolution Applied | Verification Status |
| :--- | :---: | :--- | :--- | :--- | :---: |
| **DEF-01** | **P0 Critical** | [portfolio.py:L142](file:///c:/Users/sriha/Desktop/Order%20Block/backend/app/services/quant/backtesting/portfolio.py#L142) | Multi-Symbol Holding Bar Increment Bug: `pos.holding_bars` was incremented on every event popped across the multi-symbol stream rather than per-symbol candles. On 14 symbols, trades were prematurely terminated via `TIME_SQUARE_OFF` after only 3 bars (15 mins). | Removed increment from `update_mark_to_market()`. Moved to [execution.py](file:///c:/Users/sriha/Desktop/Order%20Block/backend/app/services/quant/backtesting/execution.py) inside `process_market_event()` strictly when `pos.symbol == market.symbol`. | **VERIFIED FIXED** |
| **DEF-02** | **P1 High** | [execution.py:L25](file:///c:/Users/sriha/Desktop/Order%20Block/backend/app/services/quant/backtesting/execution.py#L25), [engine.py:L130](file:///c:/Users/sriha/Desktop/Order%20Block/backend/app/services/quant/backtesting/engine.py#L130) | Hardcoded ₹0.05 Tick Sizes: Execution simulator assumed ₹0.05 tick size for all NSE equities, ignoring sub-₹250 NSE tick size schedules and dynamic instrument metadata. | Implemented `get_tick_size(symbol)` in [universe.py](file:///c:/Users/sriha/Desktop/Order%20Block/backend/app/services/market_data/universe.py) and linked `_get_effective_tick_size()` dynamically in `ExecutionSimulator`. | **VERIFIED FIXED** |
| **DEF-03** | **P1 High** | [journal.py:L80](file:///c:/Users/sriha/Desktop/Order%20Block/backend/app/api/v1/journal.py#L80) | Unsafe JSON-Only Journal Persistence: Trade history was written to a local `.json` file without database transaction guarantees or ACID rollback protection on crashes. | Integrated SQLAlchemy async session transactions via `AsyncSessionLocal()` committing directly to the relational `Trade` model with automatic rollback on error. | **VERIFIED FIXED** |
| **DEF-04** | **P2 Medium** | [execution.py:L21](file:///c:/Users/sriha/Desktop/Order%20Block/backend/app/services/quant/backtesting/execution.py#L21) | Missing Friction Isolation Modes: Simulator lacked explicit flags to disentangle gross trading alpha from statutory taxes, exchange charges, bid-ask spread, and slippage. | Added `zero_cost_mode`, `brokerage_only_mode`, `slippage_only_mode`, `spread_only_mode`, and `cost_multiplier` directly to `ExecutionSimulator` and `EventDrivenBacktester`. | **VERIFIED FIXED** |

---

## 2. In-Depth Root Cause & Code Corrections

### A. Resolution of the Premature Exit Bug (`DEF-01`)
In `portfolio.py`, `update_mark_to_market` is invoked on every single `MarketEvent` popped from `MarketDataHandler`. Because 14 stocks stream concurrently in chronological order, every 5-minute time slice popped 14 distinct events. The original code executed:
```python
# DEFECTIVE CODE:
for pos in self.open_positions.values():
    pos.holding_bars += 1  # Incremented 14 times per 5-minute interval!
```
Consequently, a trade reached `max_holding_bars = 40` within 3 intervals ($3 \times 14 = 42$ bar increments = 15 minutes of real market time). Price had zero opportunity to reach its intended target, forcing an unintended market exit at `TIME_SQUARE_OFF`.

**Corrected Implementation in `execution.py`:**
```python
# CORRECTED IMPLEMENTATION:
for trade_id, pos in portfolio.open_positions.items():
    if pos.symbol != market.symbol:
        continue

    # Incremented ONLY on genuine candles of that specific symbol:
    pos.holding_bars += 1
```
As verified in [TRADE_LEVEL_FORENSICS.csv](file:///c:/Users/sriha/Desktop/Order%20Block/TRADE_LEVEL_FORENSICS.csv), trades now hold for their intended natural lifecycle (up to 45 bars / 225 minutes).

---

### B. Relational Transactional Journal Persistence (`DEF-03`)
In [journal.py](file:///c:/Users/sriha/Desktop/Order%20Block/backend/app/api/v1/journal.py), `persist_trade_to_db` was introduced to enforce ACID transactional integrity:
```python
async def persist_trade_to_db(rec: Dict) -> bool:
    try:
        async with AsyncSessionLocal() as session:
            async with session.begin():
                stmt = select(Trade).where(Trade.id == rec["trade_id"])
                res = await session.execute(stmt)
                if res.scalar_one_or_none():
                    return False
                trade_obj = Trade(
                    id=rec["trade_id"],
                    symbol=rec["symbol"],
                    trade_type=rec["environment"],
                    direction=rec["direction"],
                    status="COMPLETED",
                    quantity=rec["quantity"],
                    planned_entry=rec["planned_entry"],
                    actual_entry=rec["actual_entry"],
                    planned_target=rec.get("target_price", rec["actual_entry"] * 1.01),
                    planned_stop_loss=rec.get("stop_loss", rec["actual_entry"] * 0.99),
                    actual_exit=rec["actual_exit"],
                    entry_time=datetime.datetime.now(datetime.timezone.utc),
                    exit_time=datetime.datetime.now(datetime.timezone.utc),
                    gross_pnl=rec["gross_pnl"],
                    brokerage_and_taxes=rec["brokerage_and_taxes"],
                    net_pnl=rec["net_pnl"],
                    exit_reason=rec["exit_reason"],
                    notes=rec.get("notes", "")
                )
                session.add(trade_obj)
            return True
    except Exception as e:
        logger.error(f"Database transaction failed: {e}")
        return False
```

---

## 3. Look-Ahead Bias & Contamination Audit
- **Zero Future Price Contamination:** All indicators (ATR, moving averages, daily session anchors) calculate causal values using slice-based past history (`bars[:i+1]`).
- **One-Bar Execution Lag:** Verified that signals emitted on bar $t$ are filled on bar $t+1$ at Open price plus conservative spread slippage.
- **Intrabar Conflict Resolution:** When both target and stop loss fall within the High-Low span of bar $t+1$, the engine assumes Stop Loss triggered first.
