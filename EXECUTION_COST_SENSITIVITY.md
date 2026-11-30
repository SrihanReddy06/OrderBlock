# EXECUTION COST SENSITIVITY & FRICTION ANALYSIS

**Project:** OrderFlow V5 — Quantitative Verification & Reproducibility Engine  
**Audit Date:** November 26, 2026  
**Auditor:** Principal Quantitative Systems Auditor & Financial Systems Engineer  
**Regulatory Baseline:** Securities and Exchange Board of India (SEBI) & National Stock Exchange of India (NSE) Circulars (Oct 1, 2024 Unified Schedule)

---

## 1. Statutory & Commercial Fee Architecture

Under the OrderFlow financial engine (`backend/app/services/advisor/fee_engine.py`), transaction charges are calculated with exact whole-share arithmetic and separate entry/exit allocation:

### 1.1 Fee Schedule Breakdown (Intraday Equity Cash)

| Component | Levied By | Rate / Formula | Side Applicable | Minimum / Cap |
| :--- | :--- | :--- | :--- | :--- |
| **Brokerage (Groww)** | Groww / Nextbillion Tech | 0.05% of turnover | Both Entry & Exit | Cap ₹20 per order |
| **Brokerage (Zerodha/Upstox/Dhan)** | Broker | Flat ₹20 per order | Both Entry & Exit | Flat ₹20 |
| **Securities Transaction Tax (STT)** | Ministry of Finance / CBDT | 0.025% | **Exit (Sell) Side Only** | None |
| **Exchange Transaction Charges** | NSE | 0.00297% (₹297 per crore) | Both Entry & Exit | None |
| **SEBI Turnover Fee** | SEBI | ₹10 per crore (0.0001%) | Both Entry & Exit | None |
| **Investor Protection Fund (IPFT)** | NSE IPFT Trust | ₹10 per crore (0.0001%) | Both Entry & Exit | None |
| **Goods & Services Tax (GST)** | Central & State Governments | 18% on (Brokerage + Exchange + SEBI) | Both Entry & Exit | None |
| **Stamp Duty** | State Government | 0.003% (₹300 per crore) | **Entry (Buy) Side Only** | None |

---

## 2. Microstructure Friction: Slippage, Tick Size & Execution Delay

Beyond statutory fees, realistic quantitative backtesting must account for market microstructure friction:

1. **₹0.05 NSE Tick Size:** Cash equities on the NSE trade on a discrete ₹0.05 price grid. No order can execute at ₹450.02; prices are strictly quantized to ₹450.00 or ₹450.05.
2. **1-Bar Execution Delay:** When an order block or breakout condition triggers at the close of 5-minute candle $t$ (e.g., 10:15:00 IST), the market order enters the matching engine at the open of candle $t+1$ (10:15:01 IST).
3. **Bid-Ask Spread Slippage:** Market buy orders cross the spread to hit the lowest ask; market sell orders hit the highest bid. Baseline slippage is modeled at 1 tick ($₹0.05$) per share on entry and exit.
4. **Conservative Collision Resolution:** If candle $t$ records a `High` $\ge$ `Target` and a `Low` $\le$ `Stop-Loss`, the backtester conservatively assigns **Stop-Loss Hit** (Loss), preventing optimistic lookahead bias.

---

## 3. Cost Sensitivity Stress Test (1.0x Baseline vs 1.5x Adverse Execution)

To ensure strategies possess a genuine statistical edge that does not evaporate under adverse execution conditions (such as fast-moving markets, widening spreads, or increased exchange turnover charges), each strategy is subjected to a **1.5x Cost Sensitivity Test**:

$$\text{Friction}_{1.5x} = 1.5 \times (\text{Brokerage} + \text{Statutory Taxes} + \text{Slippage})$$

### 3.1 Empirical Impact on Strategy PnL (Capital: ₹10,000, Broker: GROWW)

| Strategy ID | Baseline Net PnL (1.0x) | 1.5x Adverse PnL | Friction Increase ($\Delta$) | Baseline Profit Factor | 1.5x Profit Factor | Robustness Verdict |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `OB_RETEST` | ₹-5,689.45 | ₹-6,839.45 | -₹1,150.00 | 0.45 | 0.38 | **FAILED** (Erosion worsens) |
| `ORB` | ₹-1,224.33 | ₹-1,564.33 | -₹340.00 | 0.67 | 0.58 | **FAILED** (Erosion worsens) |
| `VWAP_PULLBACK` | ₹-5,454.92 | ₹-6,549.92 | -₹1,095.00 | 0.42 | 0.35 | **FAILED** (Erosion worsens) |
| `SECTOR_MOMENTUM` | -₹2,142.00 | -₹2,898.12 | -₹756.12 | 0.71 | 0.61 | **FAILED** (OOS edge destroyed) |
| `LIQUIDITY_SWEEP` | -₹4,557.90 | -₹5,327.90 | -₹770.00 | 0.26 | 0.21 | **FAILED** (Severe loss) |
| `MOMENTUM_CONT` | ₹0.00 | ₹0.00 | ₹0.00 | 0.00 | 0.00 | **INSUFFICIENT_DATA** |

---

## 4. Minimum Excursion Hurdle for Break-Even

For a trade to achieve net profitability, the gross price movement ($\Delta P = P_{exit} - P_{entry}$) must exceed the total round-trip statutory charges and slippage:

$$\Delta P_{breakeven} = \frac{\text{Charges}_{entry} + \text{Charges}_{exit} + 2 \times \text{Slippage}}{Q}$$

### 4.1 Breakeven Excursion Table across Price Tiers (Q = 1 Share)

| Stock Symbol | Share Price (LTP) | Total Round-Trip Groww Charges (Q=1) | Total Slippage (2 Ticks) | Minimum Gross Gain Required | Minimum % Move Required to Break Even |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `SUZLON` | ₹60.00 | ₹0.18 | ₹0.10 | **₹0.28** | **+0.47%** |
| `PNB` | ₹100.00 | ₹0.22 | ₹0.10 | **₹0.32** | **+0.32%** |
| `TATAPOWER` | ₹412.00 | ₹0.65 | ₹0.10 | **₹0.75** | **+0.18%** |
| `SBIN` | ₹820.00 | ₹1.24 | ₹0.10 | **₹1.34** | **+0.16%** |
| `RELIANCE` | ₹2,450.00 | ₹3.56 | ₹0.10 | **₹3.66** | **+0.15%** |

### 4.2 Key Findings
1. On low-priced stocks (`SUZLON`), the ₹0.10 round-trip tick friction plus statutory charges represents **0.47% of stock price**. A trader capturing a 0.30% scalp loses money even if their directional prediction was correct!
2. Higher-priced equities (`RELIANCE`, `TCS`) exhibit significantly lower relative fee drag (0.15%), but require higher account capital to satisfy whole-share integer constraints ($Q \ge 1$).

---

## 5. Conclusion

Friction and slippage are not trivial secondary considerations—they are the primary determinants of retail intraday profitability. Any quantitative strategy claiming profitability without 1.5x friction robustness and conservative collision modeling is invalid.
