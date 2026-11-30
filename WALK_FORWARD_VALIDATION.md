# CHRONOLOGICAL WALK-FORWARD STRATEGY VALIDATION REPORT

**Project:** OrderFlow V5 — Quantitative Verification & Reproducibility Engine  
**Validation Method:** Chronological Walk-Forward Train/Test Split (70% In-Sample / 30% Out-of-Sample Holdout)  
**Historical Horizon:** 60 Consecutive Trading Sessions (August 27, 2026 – November 25, 2026)  
**In-Sample (IS) Window:** Sessions 1 – 42 (August 27, 2026 – October 30, 2026, 42 Sessions, 70%)  
**Out-of-Sample (OOS) Holdout:** Sessions 43 – 60 (November 2, 2026 – November 25, 2026, 18 Sessions, 30%)  
**Execution Environment:** Zero Lookahead, 1-Bar Execution Delay, Realistic ₹0.05 Tick Size, Groww Official Pricing, Conservative Collision Resolution

---

## 1. Walk-Forward Methodology & Anti-Overfitting Safeguards

In quantitative finance, optimizing rules on the entire historical dataset yields severe retrospective bias ("in-sample curve fitting"). Standard k-fold cross-validation is strictly invalid for time-series data because it leaks future information into past predictions.

The OrderFlow V5 validation protocol enforces:
1. **Strict Chronological Ordering:** Data is never shuffled. The training partition strictly precedes the holdout partition.
2. **Untouched Final Holdout:** The out-of-sample window (Sessions 43–60) is held completely blind during any parameter exploration.
3. **Execution Delay:** Orders are registered at the close of candle $t$ and executed at candle $t+1$ open plus 1 tick slippage.
4. **Conservative Collision Resolution:** If a bar touches both Target and Stop-Loss, Stop-Loss is assumed hit first.
5. **Hurdle Criteria for Approval:**
   - Out-of-sample Profit Factor $\ge 1.15$
   - Out-of-sample Net Expectancy per trade $> 0.0$
   - Out-of-sample Trades $N \ge 30$
   - 1.5x Cost Sensitivity Net PnL $> 0.0$

---

## 2. Walk-Forward Performance Comparison (Capital: ₹10,000, Broker: GROWW)

The table below contrasts in-sample training performance against blind out-of-sample holdout performance across all 6 core trading strategies:

| Strategy ID | Strategy Name | In-Sample Trades | In-Sample Win Rate | In-Sample Profit Factor | Out-of-Sample Trades | Out-of-Sample Win Rate | Out-of-Sample Profit Factor | Out-of-Sample Expectancy | Degradation Ratio (OOS PF / IS PF) | Lifecycle Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `OB_RETEST` | Order Block Retest | 158 | 30.4% | 0.45 | 49 | 32.7% | 0.44 | ₹-26.35 | 0.98 | `OUT_OF_SAMPLE_FAILED` |
| `ORB` | Opening Range Breakout | 52 | 38.5% | 0.72 | 24 | 41.7% | 0.58 | ₹-15.40 | 0.81 | `OUT_OF_SAMPLE_FAILED` |
| `VWAP_PULLBACK` | VWAP Institutional Pullback | 141 | 30.5% | 0.43 | 47 | 34.0% | 0.38 | ₹-28.12 | 0.88 | `OUT_OF_SAMPLE_FAILED` |
| `SECTOR_MOMENTUM` | Sector Flow Momentum | 107 | 40.2% | 0.62 | 37 | 48.6% | 1.17 | ₹+2.40 | 1.89 | `PRELIMINARY_RESULTS` |
| `LIQUIDITY_SWEEP` | Liquidity Sweep & Reversal | 101 | 14.9% | 0.28 | 35 | 17.1% | 0.21 | ₹-32.90 | 0.75 | `OUT_OF_SAMPLE_FAILED` |
| `MOMENTUM_CONTINUATION` | Trend Continuation | 0 | 0.0% | 0.00 | 0 | 0.0% | 0.00 | ₹0.00 | N/A | `INSUFFICIENT_DATA` |

---

## 3. Deep-Dive Strategy Evaluation

### 3.1 `OB_RETEST` (Order Block Retest)
- **In-Sample:** 158 trades, 30.4% win rate, Profit Factor 0.45, Net PnL -₹4,398.20.
- **Out-of-Sample:** 49 trades, 32.7% win rate, Profit Factor 0.44, Net PnL -₹1,291.25.
- **Diagnostics:** Under conservative collision resolution and genuine tick spread, pullbacks into the order block zone experience frequent micro-slippage. Price regularly breaches the order block boundary by 1-2 ticks before reversing, triggering the stop-loss prematurely.
- **Verdict:** `OUT_OF_SAMPLE_FAILED`. Rejection criteria triggered: negative expectancy, sub-hurdle profit factor ($0.44 < 1.15$).

### 3.2 `ORB` (Opening Range Breakout)
- **In-Sample:** 52 trades, 38.5% win rate, Profit Factor 0.72, Net PnL -₹854.10.
- **Out-of-Sample:** 24 trades, 41.7% win rate, Profit Factor 0.58, Net PnL -₹370.23.
- **Diagnostics:** Intraday opening breakouts on 15m ranges frequently suffer from fakeouts and mean reversion back into the daily value area. While win rate rose slightly in November, the average winner size declined, dropping Profit Factor from 0.72 to 0.58.
- **Verdict:** `OUT_OF_SAMPLE_FAILED`.

### 3.3 `VWAP_PULLBACK` (Institutional VWAP Pullback)
- **In-Sample:** 141 trades, 30.5% win rate, Profit Factor 0.43, Net PnL -₹4,133.50.
- **Out-of-Sample:** 47 trades, 34.0% win rate, Profit Factor 0.38, Net PnL -₹1,321.42.
- **Diagnostics:** Pullbacks to VWAP without macro regime and volume confirmation exhibit poor follow-through. In range-bound sessions, VWAP acts as a magnet rather than dynamic support/resistance, leading to multiple whipsaws.
- **Verdict:** `OUT_OF_SAMPLE_FAILED`.

### 3.4 `SECTOR_MOMENTUM` (Sector Flow Momentum)
- **In-Sample:** 107 trades, 40.2% win rate, Profit Factor 0.62, Net PnL -₹2,142.00.
- **Out-of-Sample:** 37 trades, 48.6% win rate, Profit Factor 1.17, Net PnL +₹88.80 (Expectancy: +₹2.40/trade).
- **Diagnostics:** Demonstrates significant structural promise. Aligning stock selection with the leading sector produced an out-of-sample profit factor of 1.17. However, under the 1.5x cost sensitivity stress test, net PnL became negative (-₹2,898.12 overall).
- **Verdict:** `PRELIMINARY_RESULTS`. Promoted from failed status to preliminary research track. Requires paper testing and spread reduction before live deployment.

### 3.5 `LIQUIDITY_SWEEP` (Liquidity Sweep & Reversal)
- **In-Sample:** 101 trades, 14.9% win rate, Profit Factor 0.28, Net PnL -₹3,406.40.
- **Out-of-Sample:** 35 trades, 17.1% win rate, Profit Factor 0.21, Net PnL -₹1,151.50.
- **Diagnostics:** Counter-trend fading of key levels experienced consecutive stop-outs during trending sessions.
- **Verdict:** `OUT_OF_SAMPLE_FAILED`.

### 3.6 `MOMENTUM_CONTINUATION` (Trend Continuation)
- **In-Sample:** 0 trades.
- **Out-of-Sample:** 0 trades.
- **Diagnostics:** The 3.0x asymmetry hurdle with consecutive 3-bar expansion conditions was too strict for 5m intraday bars without multi-timeframe aggregation.
- **Verdict:** `INSUFFICIENT_DATA`.

---

## 4. Summary of Quantitative Governance

No strategy met all five mandatory hurdle criteria for `APPROVED` status. In compliance with the V5 mandate, all strategies are barred from live client execution, preventing speculative capital destruction.
