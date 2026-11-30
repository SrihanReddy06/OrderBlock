# TRADE LIFECYCLE & EXECUTION RECONCILIATION AUDIT

**Project:** OrderFlow V4 — Trade Lifecycle Monitor & Journal Synchronization  
**Date:** November 25, 2026  
**Auditor:** Quantitative Systems Architect & Financial Compliance Lead  

---

## 1. Trade Lifecycle Architecture

In professional trading operations, a trading signal must follow a strict, auditable state machine with clear boundaries between advisory, active monitoring, execution confirmation, and ledger recording.

```
+------------------------+
| 1. Candidate Screening | (218 Equities + Cash Universe)
+-----------+------------+
            |
            v
+------------------------+
| 2. Advisor Trade Plan  | (Capital Solver, Groww Fees, Whole Shares, Plan ID)
+-----------+------------+
            |
            v (User confirms start)
+------------------------+
| 3. Active Trade Monitor| (Idempotent tracking by plan_id)
+-----------+------------+
            |
            +---> WAITING_FOR_ENTRY (Limit zone reached?)
            |
            +---> POSITION_OPEN (User confirms actual fill price)
            |
            +---> TARGET_ALERT / SL_ALERT (Level breached)
            |
            v (User records manual exit)
+------------------------+
| 4. Journal Persistence | (Single authoritative record in trading_journal.json)
+------------------------+
```

---

## 2. Key Forensic Fixes & Invariants

### 2.1 Deduplication & Idempotency by `plan_id`
- **Previous Vulnerability:** Repeated clicks or network retries on "Start Guided Trade" created duplicate trade instances for the same plan (e.g. 3 active INFY trades running concurrently).
- **V4 Invariant:** In `backend/app/services/trading/monitor.py`, `start_trade()` checks existing monitored positions. If `plan_id` is already tracked, the existing instance is returned without creating duplicates.
- Cleaned and verified in `backend/data/active_monitored_trades.json` (reduced duplicate INFY trades down to 1).

### 2.2 Alerts vs Autonomous Execution
- **Safety Rule:** OrderFlow V4 **never** executes orders autonomously or risks user capital without explicit confirmation.
- When market price touches the target or stop-loss, the monitor updates state to `TARGET_ALERT` or `SL_ALERT` and dispatches high-priority notifications.
- The trade remains in active monitor until the user explicitly calls `record_manual_exit()` with the actual fill price obtained in their broker terminal.

### 2.3 Single Authoritative Fill & Journal Persistence
- Calling `record_manual_exit()` performs an atomic update:
  1. Computes final gross PnL, statutory charges, GST, and net realized PnL.
  2. Creates a single authoritative `JournalTradeRecord` stamped with exchange time, strategy ID, regime, and environment tag.
  3. Appends record to `backend/data/trading_journal.json`.
  4. Deletes the trade from `active_monitored_trades.json`.
  5. Refreshes aggregated journal statistics (Win Rate, Profit Factor, Fee Drag).

---

## 3. Environment Isolation & Test Quarantine

To guarantee zero contamination of live user performance:
- Monitored trades and journal entries carry an explicit `environment` string:
  - `LIVE`: Authoritative user trades.
  - `PAPER`: Virtual paper trading executions.
  - `HISTORICAL_SAMPLE`: Validated historical sample trades.
  - `TEST_QUARANTINE`: Isolated automated test records.
- Automated tests pass `environment="TEST"`, preventing test runs from writing to production storage.
- The frontend Journal view features dedicated tabs allowing users to audit both live records and quarantined test records independently.

---

## 4. Verification

Tested via `test_live_monitor_lifecycle` in `test_advisor.py` and `test_scenario_p_manual_exit_sync` in `test_v2_acceptance_scenarios.py`. Both pass 100% with atomic state transitions and zero trade duplication.
