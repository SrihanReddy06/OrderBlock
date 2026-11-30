# OrderFlow Validation & Quality Assurance Plan

---

### 1. Validation Objectives

To ensure mathematical precision, algorithmic fidelity to the publicly disclosed OrderBlock design, and reliable software engineering, OrderFlow is subjected to a multi-tiered automated verification suite.

---

### 2. Validation Suite Architecture

```mermaid
graph TD
    A[Unit & Math Verification] --> E[System Gate]
    B[Structural & OB Detection Tests] --> E
    C[Groww Fee Engine Official Parity] --> E
    D[Capital-Aware Advisor Solver Tests] --> E
    E --> F[Event-Driven Backtest & Invariance Engine]
    F --> G[End-to-End API & Integration Suite]
```

---

### 3. Verification Test Specifications

#### Test Suite 1: Quantitative Excursion & Asymmetry Tests (`test_quant_ranking.py`)
1. **Historical ADR Accuracy:**
   - Fixture: 35 daily candles with known high/low spreads.
   - Verify: $\frac{1}{35}\sum (H-L)$ matches frozen baseline within 0.0001 precision.
2. **2:1 Asymmetry Rule Verification:**
   - Case A: $Open = 100, High = 105, Low = 98$. $E_{up} = 5, E_{down} = 2$. $5 > 2(2) \implies$ Classified as `BULLISH`.
   - Case B: $Open = 100, High = 105, Low = 97$. $E_{up} = 5, E_{down} = 3$. $5 \ngtr 2(3) \implies$ Classified as `CHOPPY`.
   - Case C: $Open = 100, High = 102, Low = 93$. $E_{up} = 2, E_{down} = 7$. $7 > 2(2) \implies$ Classified as `BEARISH`.
3. **Sector Diversification Constraint:**
   - Fixture: Top 4 Bullish stocks: 1. `HDFCBANK` (Banking), 2. `ICICIBANK` (Banking), 3. `RELIANCE` (Energy), 4. `TCS` (IT).
   - Expected 3 Picks: `HDFCBANK`, `RELIANCE`, `TCS`. (`ICICIBANK` skipped due to Banking sector duplicate).
4. **Corporate Event Exclusion:**
   - Fixture: Top stock has `has_event_today = True`.
   - Verify: Retains Top 20 ranking but is disqualified from the 3 daily selected picks.

#### Test Suite 2: Smart Money Structure & Zero Look-Ahead (`test_order_block.py`)
1. **Swing Point Temporal Invariance:**
   - Ensure swing point at bar $k$ is never marked or accessed prior to the close of bar $k+2$.
   - Feed candles sequentially one-by-one: assert that bar $k$'s status remains `PENDING` until timestamp of bar $k+2$ is completed.
2. **Break of Structure (BoS) Validation:**
   - Wicks penetrating swing high do NOT constitute BoS (must be a candle body close $Close > SwingHigh$).
3. **Fair Value Gap (FVG) Identification:**
   - Gap bounds correctly computed as $[High(k-2), Low(k)]$ for bullish imbalance.
4. **Order Block State Lifecycle:**
   - Active $\to$ Retested when price enters $[Low, High]$.
   - Invalidation triggered immediately when price closes below $S_1$.

#### Test Suite 3: Brokerage & Regulatory Fee Engine (`test_fee_engine.py`)
Compare engine output against Groww official pricing calculator examples:
1. **Intraday Trade: Buy 100 shares @ ₹500, Sell @ ₹510 (Turnover: ₹50,000 / ₹51,000)**
   - Buy Brokerage: $\min(20, 0.05\% \times 50000) = ₹20.00$
   - Sell Brokerage: $\min(20, 0.05\% \times 51000) = ₹20.00$
   - Total Brokerage: ₹40.00
   - STT (Sell only): $0.025\% \times 51000 = ₹12.75$
   - NSE Exchange Charges: $0.00297\% \times 101000 = ₹2.9997 \approx ₹3.00$
   - Stamp Duty (Buy only): $0.003\% \times 50000 = ₹1.50$
   - SEBI Turnover: $0.0001\% \times 101000 = ₹0.10$
   - IPFT: $0.0001\% \times 101000 = ₹0.10$
   - GST (18% on Brok + Exch + SEBI + IPFT): $18\% \times (40 + 3.00 + 0.10 + 0.10) = 18\% \times 43.20 = ₹7.78$
   - Total Charges: $40 + 12.75 + 3.00 + 1.50 + 0.10 + 0.10 + 7.78 = ₹65.23$
   - Gross Profit: $(510 - 500) \times 100 = ₹1,000.00$
   - Net Profit: $1000 - 65.23 = ₹934.77$
   - Verification: Output must match formula within ₹0.05 tolerance.
2. **Break-Even Calculation:**
   - Verify that selling at $P_{BE}$ yields $Net\text{ }PnL \ge ₹0.00$ after all taxes and charges.

#### Test Suite 4: Capital-Aware Personal Advisor (`test_advisor.py`)
1. **₹1,000 Capital Allocation Test Case:**
   - Stock candidate A: Price = ₹1,850. Result: Rejected (Capital cannot buy 1 share).
   - Stock candidate B: Price = ₹450. Target = ₹465, SL = ₹443.
     - Whole shares $Q = \lfloor 1000 / 450 \rfloor = 2$ shares.
     - Investment = ₹900.
     - Verify: Capital required $\le ₹1,000.00$.
     - Verify: Risk per trade does not exceed configured risk cap.
     - Verify: Net RR computed after subtracting Groww taxes and slippage.
2. **Deterministic NO TRADE Verification:**
   - User inputs ₹200 capital (no F&O stock trades below ₹200 with valid setup).
   - Verify: Returns status `NO_TRADE` with explicit reason `REASON_INSUFFICIENT_CAPITAL`.
   - User inputs 14:50 IST timestamp.
   - Verify: Returns `NO_TRADE` with reason `REASON_MARKET_CLOSING`.

#### Test Suite 5: Trade Lifecycle State Transitions (`test_state_machine.py`)
- Test transitions:
  - `WAITING_FOR_ENTRY` $\to$ `ACTIVE_TRADE` upon tick entering OB zone.
  - `ACTIVE_TRADE` $\to$ `TARGET_REACHED` upon tick hitting $R_2$.
  - `ACTIVE_TRADE` $\to$ `STOP_LOSS_REACHED` upon tick hitting $S_1$.
  - `WAITING_FOR_ENTRY` $\to$ `INVALIDATED` if price breaches $S_1$ before entry.

---

### 4. Continuous Integration & Quality Gates

| Check | Tool | Passing Criteria |
| :--- | :--- | :--- |
| **Unit & Math Tests** | `pytest tests/` | 100% pass rate, zero assertion failures |
| **Type Integrity (Backend)** | `mypy app/` | Zero strict type violations |
| **Type Integrity (Frontend)**| `tsc --noEmit` | Zero TypeScript compiler errors |
| **Lint & Formatting** | `ruff check`, `eslint` | Zero fatal errors |
| **Zero Look-Ahead Bias** | Custom temporal replay test | Zero look-ahead leakage |
