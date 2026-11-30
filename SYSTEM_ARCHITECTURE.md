# SYSTEM ARCHITECTURE SPECIFICATION
**Project:** OrderFlow V5 — Quantitative Research & Production Trading Engine  
**Author:** Quantitative Architecture Team  
**Status:** Approved for Reconstruction  
**Version:** 5.0.0 (Event-Driven Architecture)

---

## 1. Architectural Overview

OrderFlow V5 is a modular, event-driven quantitative trading platform engineered specifically for Indian equity markets (NSE). The system enforces strict mathematical rigor, deterministic execution simulation, causal indicator computation, and real broker fee economics.

```mermaid
flowchart TD
    subgraph MarketData [Market Data Layer]
        CSV[Genuine NSE 5m Archive] --> MDH[MarketDataHandler]
        FEED[Live WebSocket / Upstox API] --> AGG[CandleAggregator 1m / 5m]
        AGG --> MDH
        CAL[SessionCalendar & Holiday Rules] --> MDH
    end

    subgraph EventStream [Chronological Event Stream]
        MDH -->|MarketEvent| LOOP[Deterministic Event Loop]
    end

    subgraph QuantCore [Unified Strategy Core]
        LOOP -->|MarketEvent| STRAT[Strategy Engine: BaseStrategy]
        STRAT -->|Causal Indicator Slicing| EVAL[Rule Evaluation]
        EVAL -->|SignalEvent| RISK[RiskManager & CapitalSolver]
    end

    subgraph FinancialEngine [Financial & Risk Engine]
        RISK -->|Whole-Share Sizing| CS[CapitalSolver]
        CS -->|Brokerage & Statutory Taxes| FEE[GrowwFeeEngine / Multi-Broker]
        RISK -->|OrderEvent| SIM[ExecutionSimulator]
    end

    subgraph ExecutionPortfolio [Execution & Portfolio State]
        SIM -->|1-Bar Execution Delay| FILL[FillEvent]
        FILL -->|Cash Deduction & Lock| PORT[PortfolioManager]
        PORT -->|Mark-to-Market Markings| PERF[PerformanceAnalyzer]
    end

    subgraph PresentationLayer [API & Frontend UI]
        PERF -->|Run Metrics & CI| API[FastAPI Endpoints]
        PORT -->|Equity Curve & Positions| API
        API -->|JSON / WebSockets| NEXT[Next.js 14 Frontend Terminal]
    end
```

---

## 2. Core Architectural Subsystems

### 2.1 Market Data Handler & Provenance (`backend/app/services/quant/backtesting/data_handler.py`)
- **Multi-Asset Unified Stream:** Compiles discrete instrument time series into a single chronologically unified sequence sorted strictly by `(timestamp, symbol)`.
- **Causal History Windowing:** The `get_as_of_history(symbol, lookback)` interface guarantees that no strategy or indicator can observe bars beyond the current execution timestamp $T$.
- **Physical Geometry Enforcement:** Validates candle constraints ($\text{High} \ge \max(\text{Open}, \text{Close})$ and $\text{Low} \le \min(\text{Open}, \text{Close})$) and tags session transitions (`is_session_open`, `is_session_close`).

### 2.2 Unified Strategy Engine (`backend/app/services/quant/strategies/`)
- **Single-Source Principle:** The same deterministic strategy implementation (`BaseStrategy`) powers Historical Backtesting, Market Replay, Paper Trading, and the Live Trade Advisor.
- **Intraday Session Isolation:** Employs `self.session_bars` alongside `self.bars_history`. Session statistics (running open, running high, running low, volume averages, opening ranges) reset cleanly on session boundaries, preventing multi-day state leakage.
- **Causal Rolling Calculations:** All indicators (ATR, VWAP, swing highs/lows) slice strictly up to the current evaluation index in $O(1)$ or bounded $O(K)$ lookback windows.

### 2.3 Financial Engine & Capital Solver (`backend/app/services/advisor/`)
- **Fee Engine (`fee_engine.py`):** Authoritative, versioned implementations of broker pricing schedules (Groww, Zerodha, Upstox, Dhan) including SEBI turnover charges, STT (0.025% on sell for intraday), Exchange transaction charges, GST (18% on brokerage + turnover), stamp duty (0.003% on buy), and IPFT.
- **Capital Solver (`capital_solver.py`):** Solves the exact integer quantity $Q \in \mathbb{Z}^+$ such that:
  $$\text{Entry Cost}(Q) + \text{Charges}_{\text{buy}}(Q) \le \text{Available Cash}$$
  $$\text{Loss at Stop}(Q) + \text{Charges}_{\text{total}}(Q) + \text{Slippage}(Q) \le \text{Risk Budget}$$
  $$\text{Net R:R}(Q) = \frac{\text{Gross Profit}(Q) - \text{Charges}_{\text{target}}(Q) - \text{Slippage}(Q)}{\text{Loss at Stop}(Q) + \text{Charges}_{\text{stop}}(Q) + \text{Slippage}(Q)} \ge \text{Min Net RR}$$

### 2.4 Event-Driven Backtesting Engine (`backend/app/services/quant/backtesting/`)
- **Events Model (`events.py`):** Immutable event classes (`MarketEvent`, `SignalEvent`, `OrderEvent`, `FillEvent`).
- **Portfolio Accounting (`portfolio.py`):** Tracks authentic portfolio cash, reserved margin, and open positions. Prevents unbacked concurrent leverage—once capital is committed to an active position, available buying power decreases immediately.
- **Realistic Execution Simulation (`execution.py`):**
  - **1-Bar Execution Delay:** Signals emitted at bar $T$ close are executed at bar $T+1$ open.
  - **Conservative Conflict Resolution:** When a candle touches both Target and Stop-Loss within the same OHLC bar, the simulator assumes the Stop-Loss was triggered first (`CONSERVATIVE_CONFLICT_SL`).
  - **Tick Size Quantization:** All entry, stop, and target levels snap to ₹0.05 NSE equity tick grids.
  - **Discrete Slippage:** Single-point bid-ask spread and impact friction modeling.

### 2.5 Performance & Walk-Forward Analytics (`analytics.py`)
- Computes Wilson Score 95% Confidence Intervals for win rates.
- Risk-adjusted return statistics: Sharpe, Sortino, Calmar, and Maximum Drawdown.
- Chronological walk-forward validation (70% in-sample, 30% out-of-sample) with parameter sensitivity checks (1.5x execution cost stress testing).

---

## 3. Environment Isolation & Safety Invariants

| Environment | Capital Mode | Order Placement | Execution Engine | Journal Persistence |
| :--- | :--- | :--- | :--- | :--- |
| **Historical Backtest** | Virtual Historical | Virtual Simulation | Event-Driven Backtester | Stored in `backend/data/backtests/` |
| **Paper Trading** | Virtual Paper | Simulated Fills | `TradeLifecycleMonitor` | Stored in `backend/data/paper_trading/` |
| **Live Advisor** | User Configured | Advisory Only | Live Exchange Quotes | Stored in `backend/data/trading_journal.json` |

### Non-Negotiable Safety Invariants:
1. **Zero Real-Money Execution:** The engine does not hold broker execution API keys and cannot place live exchange orders.
2. **Strategy Approval Gate:** Strategies failing out-of-sample hurdles ($\text{PF} \ge 1.15$, $N \ge 30$, $\text{PnL} > 0$) remain locked in `PAPER_TRADING` / `OUT_OF_SAMPLE_FAILED` mode.
3. **No Synthetic Data Contamination:** Synthetic demo streams are strictly isolated and disabled by default when evaluating trading plans.
