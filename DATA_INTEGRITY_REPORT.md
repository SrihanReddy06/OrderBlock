# DATA INTEGRITY REPORT
**Project:** OrderFlow V5 — Market Data Layer  
**Module:** Aggregator, Feed Handler, and Session Calendar  
**Status:** Audited & Enforced  
**Version:** 5.0.0

---

## 1. Market Data Provenance & File Verification

OrderFlow V5 relies on genuine historical 5-minute equity observations downloaded from authorized NSE sources for all backtesting and validation experiments.

### 1.1 Dataset Manifest & SHA-256 Checksums

The historical data directory (`backend/data/historical/`) is sealed with a cryptographic manifest:
- **Manifest File:** [`dataset_manifest.json`](file:///c:/Users/sriha/Desktop/Order%20Block/backend/data/historical/dataset_manifest.json)
- **Manifest Checksum:** `09d6c6ef15573aeb7bc67a718b525d8bf59cf17d23d8c1c4f5ea087cb3d4d42b`
- **Instruments Covered:** 14 liquid NSE equities (TATAPOWER, SBIN, RELIANCE, TCS, INFY, ICICIBANK, HDFCBANK, LT, BHARTIARTL, AXISBANK, ITC, KOTAKBANK, HINDUNILVR, WIPRO).
- **Date Range:** August 27, 2026 to November 25, 2026 (60 continuous trading sessions).
- **Total Historical Bars:** 61,516 five-minute OHLCV bars.

---

## 2. Data State Machine & Quality Rules

Every market quote and candle passes through explicit quality classification:

```mermaid
stateDiagram-v2
    [*] --> Ingestion

    Ingestion --> INVALID: OHLC geometry violation or Negative Volume
    Ingestion --> INCOMPLETE: Unclosed candle received during active session
    Ingestion --> STALE: Tick timestamp older than 15 minutes
    Ingestion --> UNAVAILABLE: Exchange closed or upstream network failure
    Ingestion --> VALID: Full causal OHLCV verified

    INVALID --> Discard: Log telemetry warning
    INCOMPLETE --> Buffer: Await final close
    STALE --> Fallback: Mark STALE & reject trading recommendations
    UNAVAILABLE --> NoTrade: Return DATA_UNAVAILABLE plan
    VALID --> ExecutionPipeline: Process through Quant Core
```

### Quality Validation Invariants:
1. **Geometry Constraints:**
   $$\text{High} \ge \max(\text{Open}, \text{Close})$$
   $$\text{Low} \le \min(\text{Open}, \text{Close})$$
   $$\text{Volume} \ge 0$$
   Any bar violating physical candle geometry is immediately tagged `INVALID` and corrected or discarded.
2. **Candle Incompleteness Protection:** Only closed bars with definitive close prices are passed to strategy evaluators. Unclosed, active 5m candles cannot generate signals.
3. **Session Timing Boundaries:** All timestamps are normalized to Indian Standard Time (`UTC+05:30`). Exchange sessions operate strictly from 09:15:00 IST to 15:30:00 IST.

---

## 3. Exchange Calendar & Holiday Rules

The `session_calendar.py` module enforces authentic NSE trading schedules:
- **Normal Trading Day:** 09:15 IST to 15:30 IST (Monday through Friday).
- **Intraday Entry Window:** 09:20 IST to 14:45 IST. New trading plans are rejected past 14:45 IST (`REASON_SESSION_CLOSING`).
- **MIS Square-Off Cutoff:** 15:15 IST. All open intraday positions are forcefully closed at market price (`TIME_SQUARE_OFF`).
- **Official 2026 Holidays:** Integrated official NSE holiday schedule (including Republic Day, Mahashivratri, Holi, Good Friday, Eid, Independence Day, Mahatma Gandhi Jayanti, Diwali, Gurunanak Jayanti, Christmas). On designated holidays, the system emits `MARKET_CLOSED` and rejects all trade generation.

---

## 4. Synthetic Demo Isolation

- Synthetic demonstration mode is strictly decoupled from the production quantitative pipeline.
- When evaluating user trade plans or running backtests, the engine queries genuine exchange quotes or archived historical datasets.
- Synthetic random walk feeds are never allowed to fabricate order blocks, ADR percentages, or trading approvals.
