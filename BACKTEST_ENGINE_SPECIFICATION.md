# BACKTEST ENGINE SPECIFICATION
**Project:** OrderFlow V5 — Event-Driven Quantitative Engine  
**Module:** Simulation & Analytics Core (`backend/app/services/quant/backtesting/`)  
**Status:** Implemented & Verified  
**Version:** 5.0.0

---

## 1. Engine Philosophy & Design Goals

Legacy backtesting engines often suffer from severe structural defects:
1. **Look-ahead bias:** Executing at the same bar's close or using the entire session's high/low before it occurs.
2. **Unbacked cash reuse:** Evaluating individual trades in isolation, allowing multiple concurrent trades to independently allocate the same capital.
3. **Optimistic conflict resolution:** Assuming favorable targets were hit when both Stop-Loss and Target are touched within the same candle.
4. **Friction omission:** Omitting statutory taxes, exchange fees, and bid-ask slippage.

OrderFlow V5 eliminates all four biases via a **chronological, event-driven, portfolio-aware simulation engine**.

---

## 2. Event Lifecycle & Processing Sequence

```mermaid
sequenceDiagram
    participant DH as MarketDataHandler
    participant PM as PortfolioManager
    participant ES as ExecutionSimulator
    participant SE as StrategyEngine
    participant RM as RiskManager

    DH->>PM: 1. update_mark_to_market(timestamp, current_prices)
    DH->>ES: 2. process_market_event(MarketEvent)
    Note over ES,PM: Check pending limit orders against Bar Open<br/>Check open positions for SL/Target hits
    ES-->>PM: on_entry_fill() & on_exit_fill()
    DH->>SE: 3. on_market_event(MarketEvent)
    SE-->>RM: SignalEvent (if conditions met)
    RM->>PM: Check available_buying_power
    RM-->>ES: submit_order(OrderEvent)
    Note over ES: Queued for execution on NEXT bar open (1-bar delay)
```

---

## 3. Strict Execution Simulation Invariants

### 3.1 One-Bar Execution Delay
Signals generated at timestamp $T$ (on bar close) are queued and executed strictly at timestamp $T+1$ (on the open of the next bar):
$$P_{\text{fill-entry}} = \text{Open}_{T+1} + \delta_{\text{slip}}$$
This prevents impossible instantaneous execution at the signal candle's closing price.

### 3.2 Conservative Conflict Resolution
If an open position's target price and stop-loss price are both within the candle's $[\text{Low}, \text{High}]$ range:
$$\text{Candle High} \ge P_{\text{target}} \quad \land \quad \text{Candle Low} \le P_{\text{stop-loss}}$$
The engine applies the **Conservative Execution Rule**:
- The Stop-Loss is assumed to have been triggered first.
- Exit reason is recorded as `CONSERVATIVE_CONFLICT_SL`.
- Prevents overestimating strategy win rate during wide volatile bars.

### 3.3 Tick-Grid Alignment
All executed prices snap to the NSE ₹0.05 tick increment:
$$P_{\text{aligned}} = \text{Round}\left(\frac{P}{0.05}\right) \times 0.05$$

---

## 4. Portfolio Cash Accounting State Machine

```mermaid
stateDiagram-v2
    [*] --> IdleCash: Initial Capital Deposited

    IdleCash --> ReservedMargin: Entry Fill Event (Cash Locked)
    note right of ReservedMargin
        Available Buying Power decreases immediately.
        Concurrent trades cannot reuse this cash.
    end note

    ReservedMargin --> ReservedMargin: Mark-to-Market Price Updates
    ReservedMargin --> IdleCash: Exit Fill Event (SL / Target / Square-off)
    note left of IdleCash
        Proceeds credited minus exit fees & taxes.
        Realized P&L added to cash balance.
    end note
```

---

## 5. Statistical Performance & Walk-Forward Metrics

### 5.1 Wilson Score 95% Confidence Interval for Win Rate
For $W$ wins out of $N$ trades ($p = W/N$), with critical value $z = 1.96$:
$$\text{CI}_{\text{lower, upper}} = \frac{p + \frac{z^2}{2N} \pm z \sqrt{\frac{p(1-p)}{N} + \frac{z^2}{4N^2}}}{1 + \frac{z^2}{N}}$$

### 5.2 Chronological Walk-Forward Split
- **In-Sample Partition (70% of historical sessions):** Used for baseline signal generation and parameter observation.
- **Out-of-Sample Partition (30% of historical sessions):** Unseen chronological out-of-sample data.
- **Hurdle Criteria:** A strategy is approved if and only if:
  $$\text{Sample Size } N \ge 30$$
  $$\text{Out-of-Sample Profit Factor } \text{PF}_{\text{OOS}} \ge 1.15$$
  $$\text{Net P&L } > 0 \quad (\text{after full official Groww charges})$$
  $$\text{Cost Sensitivity: } \text{Net P&L}_{1.5\times \text{friction}} > 0$$
