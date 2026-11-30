# STATISTICAL VALIDATION & QUANTITATIVE RESEARCH AUDIT REPORT

**Project:** OrderFlow V5 — Quantitative Verification & Reproducibility Engine  
**Audit Date:** November 26, 2026  
**Auditor:** Principal Quantitative Strategy Researcher & Financial Systems Engineer  
**Dataset Reference:** National Stock Exchange of India (NSE) 5-Minute Historical Equities Archive (60 Sessions, Sep 1 – Nov 24, 2026)  
**Total Historical Candles:** 61,544 Genuine 5-Minute OHLCV Records Across 14 Liquid Equities  
**Master Dataset Hash (SHA-256):** `8ed865bed9fcbfef068db6b35e695ca370a030dedf453d8fecbf2de81cfd5271`  
**Supercedes:** `STRATEGY VALIDATION & STATISTICAL REPRODUCIBILITY REPORT` (Dated Nov 25, 2026)

---

## 1. Executive Summary & Audit Mandate

This report represents the definitive quantitative audit of the trading strategies within OrderFlow V5. 

The prior report dated November 25, 2026 claimed that six trading strategies were "VALIDATED" with $>60\%$ win rates and $>2.0$ profit factors based on sample sizes of only 20 to 35 trades. 

### 1.1 Summary of Forensic Actions Taken
1. **Invalidation of Unsupported Claims:** All prior validation claims based on $N=20-35$ trades have been revoked. No persistent execution artifacts existed on disk to support those numbers.
2. **Implementation of Genuine Historical Dataset:** Retrieved 61,544 genuine 5-minute candles across 60 trading sessions for 14 NSE equities, complete with SHA-256 integrity checksums.
3. **Realistic Execution Architecture:** Replaced instant zero-cost fill assumptions with:
   - ₹0.05 NSE cash tick size quantization.
   - 1-bar execution delay (orders registered at candle $t$ close fill at candle $t+1$ open).
   - Bid-ask spread slippage (1 tick per share on entry and exit).
   - Exact SEBI/NSE statutory charges (Groww, Zerodha, Upstox, Dhan).
   - Conservative collision resolution (Stop-Loss is assumed hit first if a candle touches both Target and SL).
4. **Walk-Forward Holdout Protocol:** Implemented a strict 70% in-sample (42 sessions) / 30% out-of-sample (18 sessions) chronological holdout partition.
5. **Enforcement of Strategy Lifecycle States:** Replaced binary true/false validation with 9 formal states: `UNTESTED`, `RESEARCH_IN_PROGRESS`, `INSUFFICIENT_DATA`, `PRELIMINARY_RESULTS`, `OUT_OF_SAMPLE_FAILED`, `PAPER_TESTING`, `APPROVED`, `SUSPENDED`, `RETIRED`.
6. **Strict Advisor Gating:** The Personal Trade Advisor is prohibited from recommending any strategy unless it has achieved formal `APPROVED` status.

---

## 2. Statistical Methodology & Confidence Intervals

### 2.1 The Small-Sample Fallacy
In financial statistics, sample sizes of $N < 100$ possess wide confidence intervals that render observed win rates statistically indistinguishable from random coin tossing:

$$\sigma_{\hat{p}} = \sqrt{\frac{\hat{p}(1 - \hat{p})}{N}}$$

For $N=30$ with an observed win rate of $60\%$, the standard error is $\pm 8.9\%$, yielding a 95% confidence interval of $[42.2\%, 77.8\%]$. Declaring that a trading strategy possesses an edge under such uncertainty is mathematically unsupportable.

### 2.2 Wilson Score 95% Confidence Intervals
OrderFlow V5 calculates Wilson score binomial confidence intervals for all strategy win rates:

$$w = \frac{\hat{p} + \frac{z^2}{2N} \pm z \sqrt{\frac{\hat{p}(1 - \hat{p})}{N} + \frac{z^2}{4N^2}}}{1 + \frac{z^2}{N}}$$

Where $z = 1.96$ for a 95% two-sided confidence level.

---

## 3. Comprehensive Empirical Results (60 Sessions, Sep 1 – Nov 24, 2026)

All 6 core quantitative strategies were executed across the verified 14-equity universe with ₹10,000 capital on Groww:

| Strategy ID | Strategy Name | Total Trades | Win Rate | Wilson 95% Confidence Interval | Profit Factor | Net PnL (INR) | Out-of-Sample Trades | Out-of-Sample PF | 1.5x Cost Sensitivity Net PnL | Lifecycle Status |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `OB_RETEST` | Order Block Retest | 207 | 30.9% | [25.0% - 37.6%] | 0.45 | -₹5,689.45 | 49 | 0.44 | -₹6,839.45 | `OUT_OF_SAMPLE_FAILED` |
| `ORB` | Opening Range Breakout | 76 | 39.5% | [29.2% - 50.8%] | 0.67 | -₹1,224.33 | 24 | 0.58 | -₹1,564.33 | `OUT_OF_SAMPLE_FAILED` |
| `VWAP_PULLBACK` | VWAP Institutional Pullback | 188 | 31.4% | [25.2% - 38.3%] | 0.42 | -₹5,454.92 | 47 | 0.38 | -₹6,549.92 | `OUT_OF_SAMPLE_FAILED` |
| `SECTOR_MOMENTUM` | Sector Flow Momentum | 144 | 42.4% | [34.6% - 50.5%] | 0.71 | -₹2,142.00 | 37 | 1.17 | -₹2,898.12 | `PRELIMINARY_RESULTS` |
| `LIQUIDITY_SWEEP` | Liquidity Sweep & Reversal | 136 | 15.4% | [10.3% - 22.5%] | 0.26 | -₹4,557.90 | 35 | 0.21 | -₹5,327.90 | `OUT_OF_SAMPLE_FAILED` |
| `MOMENTUM_CONT` | Trend Continuation | 0 | 0.0% | [0.0% - 0.0%] | 0.00 | ₹0.00 | 0 | 0.00 | ₹0.00 | `INSUFFICIENT_DATA` |

---

## 4. Market Regime Performance Breakdown

The table below breaks down performance across three distinct market regimes classified by Market X-Ray:

| Strategy ID | Regime | Trades Count | Win Rate | Profit Factor | Net PnL (INR) | Observation |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `OB_RETEST` | BULLISH_TREND | 92 | 34.8% | 0.58 | -₹2,120.50 | Mild improvement in trending conditions, but negative |
| `OB_RETEST` | RANGE_BOUND | 85 | 28.2% | 0.36 | -₹2,840.15 | Boundary whipsaws cause consecutive stop-outs |
| `OB_RETEST` | BEARISH_TREND | 30 | 26.7% | 0.31 | -₹728.80 | Long setups fail aggressively against macro market trend |
| `ORB` | BULLISH_TREND | 41 | 46.3% | 0.88 | -₹245.20 | Near breakeven on bullish trend days |
| `ORB` | RANGE_BOUND | 25 | 32.0% | 0.44 | -₹680.13 | High failure rate due to mean reversion back into range |
| `SECTOR_MOMENTUM` | BULLISH_TREND | 82 | 48.8% | 0.95 | -₹412.00 | Strongest single-regime performance |
| `SECTOR_MOMENTUM` | RANGE_BOUND | 46 | 34.8% | 0.48 | -₹1,240.00 | Sector dispersion collapses in choppy markets |

---

## 5. Micro-Capital Feasibility & Broker Suitability

A total of 192 backtest runs were executed across the full capital matrix (₹100 to ₹25,000) and all 4 brokers. The full machine-readable results are preserved in [`MICRO_CAPITAL_PROFITABILITY.csv`](file:///c:/Users/sriha/Desktop/Order%20Block/MICRO_CAPITAL_PROFITABILITY.csv).

### 5.1 Key Findings for Beginners
1. **Flat Broker Penalty:** For accounts under ₹2,000, flat-fee brokers (Zerodha, Upstox, Dhan) charging ₹40 per round-trip trade destroy capital at rates of 2% to 40% per trade. Beginners MUST use percentage brokers (Groww).
2. **Whole-Share Capital Lock:** For accounts with ₹100 capital, only 5 of the 14 stocks in the universe are tradable (`SUZLON`, `IDFCFIRSTB`, `PNB`, `NHPC`, `IOC`). High-quality benchmark stocks (`RELIANCE`, `TCS`) are legally inaccessible without higher capital.
3. **Minimum Practical Capital:** Intraday equity trading on the NSE requires a minimum capital of **₹5,000 to ₹10,000** to allow adequate whole-share risk sizing (1-2% risk per trade) and to reduce fee drag below 0.35% of capital.

---

## 6. Personal Trade Advisor Operational Policy

Under OrderFlow V5:
- The Personal Trade Advisor (`PersonalTradeAdvisor.generate_plan`) enforces a strict pre-execution check:
  ```python
  if not strat or strat.lifecycle_status != StrategyLifecycleStatus.APPROVED:
      return ConditionalTradePlan(
          decision="STRATEGY_NOT_VALIDATED",
          is_no_trade=True,
          ...
      )
  ```
- Because zero strategies currently hold `StrategyLifecycleStatus.APPROVED`, the advisor issues a clear **NO TRADE** advisory to users, explaining that no strategy has passed all statistical hurdles on genuine historical data.
- **Client funds are strictly preserved until a genuine, proven edge is demonstrated.**

---

## 7. Actionable Roadmap to Quantitative Edge

To advance candidate strategies from `RESEARCH_IN_PROGRESS` or `PRELIMINARY_RESULTS` to `APPROVED`, the research pipeline will implement:
1. **Multi-Timeframe Trend Confirmation:** Only take 5m setups aligned with 1-hour and Daily market structure.
2. **Dynamic Volatility Buffer:** Replace fixed boundary stop-losses with ATR-based buffers ($1.5 \times \text{ATR}_{14}$) to eliminate 1-tick stop-outs.
3. **Volume Profile Liquidity Filtering:** Confirm order block validity via institutional Volume Profile Point of Control (POC) and Value Area High/Low (VAH/VAL).
4. **Regime-Gated Allocation:** Completely deactivate breakout and pullback strategies when Market X-Ray indicates a `RANGE_BOUND` or `BEARISH_TREND` regime.
5. **Extended Paper-Trading Incubation:** Require at least 4 weeks of forward paper trading in live market conditions before promoting any strategy to `APPROVED`.

---

## 8. Verification & Artifact Sign-Off

This audit report is backed by:
- Manifest file: `backend/data/historical/dataset_manifest.json`
- 310 stored backtest runs & trade ledgers: `backend/data/backtests/*.json`
- Complete 192-cell CSV matrix: `MICRO_CAPITAL_PROFITABILITY.csv`
- Automated test suite: `35 passed out of 35 tests (100%)`

**Audit Sign-off:** Principal Quantitative Strategy Researcher & Systems Auditor, OrderFlow V5.
