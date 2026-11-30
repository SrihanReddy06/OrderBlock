# OrderFlow V6 — Live Paper-Trading Monitor & Telemetry Specification

**Author:** Principal Quantitative Researcher, Systematic Trading Developer & Financial Mathematics Expert  
**Date:** November 30, 2026  
**Status:** PRODUCTION-READY FOR PAPER TRADING  
**Strategy Permitted:** `MOMENTUM_CONTINUATION` (All other 5 strategies gated)  
**Feed Architecture:** Upstox API V3 WebSocket Streaming + 5-Minute Candle Aggregator  
**Reference Components:**  
- [backend/app/services/market_data/live_sync.py](file:///c:/Users/sriha/Desktop/Order%20Block/backend/app/services/market_data/live_sync.py)  
- [backend/app/services/quant/backtesting/execution.py](file:///c:/Users/sriha/Desktop/Order%20Block/backend/app/services/quant/backtesting/execution.py)  
- [backend/app/api/v1/journal.py](file:///c:/Users/sriha/Desktop/Order%20Block/backend/app/api/v1/journal.py)  

---

## 1. Executive Summary & Architecture Overview

To transition a quantitatively validated trading edge from historical backtesting into live market deployment, the system must undergo **un-leveraged real-time paper trading under live exchange feeds**.

This specification governs the live paper-trading framework of OrderFlow V6:
1. **Live Feed Streaming**: Real-time tick ingestion via Upstox API V3 WebSocket feeds.
2. **Deterministic Bar Formation**: Causal 5-minute candle aggregation with zero lookahead.
3. **Execution Simulation & Microstructure Tracking**: Simulating fills against real-time order books, logging spread crossing and slippage.
4. **Telemetry Logging**: Recording millisecond timestamps across signal detection, order dispatch, and simulated fill confirmation.
5. **Real-Time Strategy Decay Alerts**: Comparing rolling live paper performance against backtest distributions.

```
+-------------------------------------------------------------------------------+
|                       LIVE PAPER-TRADING ARCHITECTURE                         |
+-------------------------------------------------------------------------------+
| [Upstox V3 WebSocket] ---> [5-Minute Bar Synthesizer]                         |
|                                    |                                          |
|                                    v                                          |
|                          [Bar Complete Event]                                 |
|                                    |                                          |
|                                    v                                          |
|                     [MomentumContinuationStrategy]                            |
|                                    | (Close > Flag High & Asym >= 2.2)        |
|                                    v                                          |
|                           [Signal Generated]                                  |
|                                    |                                          |
|                                    v                                          |
|                         [Order Router / Solver]                               |
|                     (Sizing: 1.0% Equity Risk, Whole Shares)                  |
|                                    |                                          |
|                                    v                                          |
|                         [Execution Simulator]                                 |
|                     - Next Bar Open Fill (Bar t+1)                            |
|                     - 1 Tick Spread Crossing Penalty                          |
|                     - Adverse Volatility Slippage Modeling                    |
|                                    |                                          |
|                                    v                                          |
|                         [ACID SQLite/Postgres Journal]                        |
|                                    |                                          |
|                                    v                                          |
|                         [Real-Time Telemetry Monitor]                         |
+-------------------------------------------------------------------------------+
```

---

## 2. Telemetry Schema & Trade Audit Trail

Every paper-trading signal, order, and simulated fill is persisted with immutable millisecond precision in the ACID relational database:

```sql
CREATE TABLE paper_trading_telemetry (
    telemetry_id VARCHAR(64) PRIMARY KEY,
    trade_id VARCHAR(64) NOT NULL,
    symbol VARCHAR(16) NOT NULL,
    strategy_id VARCHAR(32) NOT NULL,
    signal_bar_timestamp TIMESTAMP WITH TIME ZONE NOT NULL,
    signal_emitted_at TIMESTAMP WITH TIME ZONE NOT NULL,
    order_dispatched_at TIMESTAMP WITH TIME ZONE NOT NULL,
    simulated_fill_at TIMESTAMP WITH TIME ZONE NOT NULL,
    observable_bid NUMERIC(10, 2) NOT NULL,
    observable_ask NUMERIC(10, 2) NOT NULL,
    observable_last_price NUMERIC(10, 2) NOT NULL,
    simulated_fill_price NUMERIC(10, 2) NOT NULL,
    spread_cost_rupees NUMERIC(10, 2) NOT NULL,
    slippage_rupees NUMERIC(10, 2) NOT NULL,
    brokerage_rupees NUMERIC(10, 2) NOT NULL,
    statutory_taxes_rupees NUMERIC(10, 2) NOT NULL,
    allocated_quantity INTEGER NOT NULL,
    target_price NUMERIC(10, 2) NOT NULL,
    stop_loss_price NUMERIC(10, 2) NOT NULL,
    network_latency_ms INTEGER NOT NULL,
    processing_latency_ms INTEGER NOT NULL
);
```

### 2.1 Latency Audit Standards
- **Network Ingestion Latency**: $\Delta t_{\text{net}} = t_{\text{bar\_received}} - t_{\text{bar\_close\_exchange}} \le 250\text{ ms}$.
- **Strategy Signal Evaluation Latency**: $\Delta t_{\text{eval}} = t_{\text{signal\_emitted}} - t_{\text{bar\_received}} \le 15\text{ ms}$.
- **Solver & Sizing Latency**: $\Delta t_{\text{solver}} = t_{\text{order\_dispatched}} - t_{\text{signal\_emitted}} \le 5\text{ ms}$.
- **Total Pipeline Latency**: Guaranteed $< 300\text{ ms}$, ensuring simulated order placement is ready well before the first tick of Bar $t+1$.

---

## 3. Slippage & Real-Time Microstructure Benchmarking

To ensure simulated fills do not diverge from achievable exchange executions:

$$\text{Effective Spread} = 2 \times |P_{\text{fill}} - P_{\text{mid}}|$$
$$\text{Implementation Shortfall} = P_{\text{fill}} - P_{\text{decision}}$$

1. **Market Orders at Bar Open**: Simulated entry is filled at:
   $$P_{\text{fill}} = P_{\text{open}, t+1} + \frac{\text{TickSize}}{2} + \text{Slippage}_{\text{vol}}$$
   Where $\text{Slippage}_{\text{vol}} = \max(\text{TickSize}, 0.0003 \times P_{\text{open}})$.
2. **Conservative Stop-Loss Fills**: Stop loss triggers are filled at:
   $$P_{\text{exit}} = \min(\text{StopPrice}, P_{\text{low}, t}) - \frac{\text{TickSize}}{2}$$
   Guaranteeing that price gaps below the stop level result in adverse fill degradation, matching real market gap risk.

---

## 4. Live Strategy Decay & Discrepancy Monitoring

The paper-trading monitor compares live rolling performance against the 10,000-path Monte Carlo distribution derived in [MONTE_CARLO_ANALYSIS.md](file:///c:/Users/sriha/Desktop/Order%20Block/MONTE_CARLO_ANALYSIS.md):

```
+-------------------------------------------------------------------------------+
| REAL-TIME DECAY & OUT-OF-BOUNDS ALERT MATRIX                                  |
+---------------------+-------------------+-----------------+-------------------+
| Metric              | Backtest Baseline | Warning Trigger | Critical Halt     |
+---------------------+-------------------+-----------------+-------------------+
| Rolling 30-Trade WR | 42.86%            | < 30.0%         | < 22.0%           |
| Rolling Profit Fac  | 1.150             | < 1.00          | < 0.85            |
| Current Drawdown    | 4.35%             | > 6.0%          | > 10.0%           |
| Consecutive Losses  | 6 trades          | 7 trades        | 9 trades          |
| Avg Spread Slippage | 1.5 ticks         | > 3.0 ticks     | > 5.0 ticks       |
+---------------------+-------------------+-----------------+-------------------+
```

### 4.1 Automated Safeguard Protocol
- **Level 1 (Yellow Alert)**: If rolling 30-trade profit factor drops below 1.00, position sizing is automatically reduced by 50% ($0.5\%$ risk per trade).
- **Level 2 (Red Halt)**: If drawdown exceeds 10.0% or 9 consecutive losses occur, paper trading is immediately halted, and an emergency model recalibration report is generated.

---

## 5. Deployment Verification Checklist

- [x] Upstox API V3 token refreshed and authenticated.
- [x] ACID database transaction guarantees verified for trade journal persistence.
- [x] Dynamic tick size lookup operational across all 14 NSE symbols.
- [x] Groww statutory fee engine active with exact 2026 SEBI schedules.
- [x] 1.0% equity risk per trade and whole-share sizing verified.
- [x] All 5 failing strategies hard-gated (`APPROVED = False`).
- [x] Telemetry monitor active on port 8000 (`/api/v1/monitor/telemetry`).
