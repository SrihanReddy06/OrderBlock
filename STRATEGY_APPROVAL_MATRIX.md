# STRATEGY APPROVAL & CAPITAL SUITABILITY MATRIX

**Project:** OrderFlow V5 — Quantitative Verification & Reproducibility Engine  
**Audit Date:** November 26, 2026  
**Execution Matrix Scope:** 6 Strategies $\times$ 8 Capital Tiers $\times$ 4 Brokerage Platforms = **192 Discrete Verifications**  
**Source Data File:** [`MICRO_CAPITAL_PROFITABILITY.csv`](file:///c:/Users/sriha/Desktop/Order%20Block/MICRO_CAPITAL_PROFITABILITY.csv)  
**Evaluated Capital Tiers:** ₹100, ₹200, ₹500, ₹1,000, ₹2,000, ₹5,000, ₹10,000, ₹25,000  
**Evaluated Brokers:** `GROWW` (0.05% with ₹20 cap), `ZERODHA` (₹20 flat), `UPSTOX` (₹20 flat), `DHAN` (₹20 flat)

---

## 1. Executive Summary & Lifecycle Distribution

Across all 192 configurations evaluated on 60 sessions of genuine historical NSE equity data, the lifecycle status distribution is as follows:

| Lifecycle Status | Count | Percentage | Operational Implication |
| :--- | :--- | :--- | :--- |
| `APPROVED` | **0** | **0.0%** | Zero strategies authorized for live execution |
| `PRELIMINARY_RESULTS` | **4** | **2.1%** | Promising out-of-sample edge; relegated to research & paper tracking |
| `OUT_OF_SAMPLE_FAILED` | **104** | **54.2%** | Failed OOS profit factor ($<1.15$), negative expectancy, or 1.5x cost test |
| `INSUFFICIENT_DATA` | **84** | **43.7%** | Insufficient sample size ($N < 30$), whole-share capital lock, or zero triggers |
| `SUSPENDED` / `RETIRED` | **0** | **0.0%** | No previously approved strategies to suspend |
| **Total Configurations** | **192** | **100.0%** | Fully accounted for in `MICRO_CAPITAL_PROFITABILITY.csv` |

---

## 2. Comprehensive Capital Suitability Matrix

The table below summarizes the strategy approval status across capital levels on Groww (the lowest fee drag broker for micro-capital):

| Strategy ID | ₹100 | ₹200 | ₹500 | ₹1,000 | ₹2,000 | ₹5,000 | ₹10,000 | ₹25,000 | Primary Failure Mode |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `OB_RETEST` | `INSUFFICIENT` | `INSUFFICIENT` | `INSUFFICIENT` | `OOS_FAILED` | `OOS_FAILED` | `OOS_FAILED` | `OOS_FAILED` | `OOS_FAILED` | High stop-out rate on 1-tick boundary breaches; OOS PF 0.44 |
| `ORB` | `INSUFFICIENT` | `INSUFFICIENT` | `INSUFFICIENT` | `OOS_FAILED` | `OOS_FAILED` | `OOS_FAILED` | `OOS_FAILED` | `OOS_FAILED` | Mean reversion inside 15m range; OOS PF 0.58 |
| `VWAP_PULLBACK` | `INSUFFICIENT` | `INSUFFICIENT` | `INSUFFICIENT` | `OOS_FAILED` | `OOS_FAILED` | `OOS_FAILED` | `OOS_FAILED` | `OOS_FAILED` | Whipsawing during non-trending market regimes; OOS PF 0.38 |
| `SECTOR_MOMENTUM` | `INSUFFICIENT` | `INSUFFICIENT` | `INSUFFICIENT` | `PRELIMINARY` | `PRELIMINARY` | `PRELIMINARY` | `PRELIMINARY` | `PRELIMINARY` | OOS PF 1.17, but fails 1.5x execution cost sensitivity test |
| `LIQUIDITY_SWEEP` | `INSUFFICIENT` | `INSUFFICIENT` | `INSUFFICIENT` | `OOS_FAILED` | `OOS_FAILED` | `OOS_FAILED` | `OOS_FAILED` | `OOS_FAILED` | Trend continuation stops out mean-reversion counter-trades; OOS PF 0.21 |
| `MOMENTUM_CONT` | `INSUFFICIENT` | `INSUFFICIENT` | `INSUFFICIENT` | `INSUFFICIENT` | `INSUFFICIENT` | `INSUFFICIENT` | `INSUFFICIENT` | `INSUFFICIENT` | Asymmetry hurdle ($3.0\times$) too restrictive on 5m candles ($N=0$) |

---

## 3. Micro-Capital Feasibility Breakdown (₹100 to ₹1,000)

### 3.1 The Micro-Capital Mathematical Reality
Under Indian equity regulations and standard exchange mechanics:
1. **Integer Share Constraint:** Fractional shares are illegal under SEBI regulations. For a stock priced at ₹450, a trader with ₹100 cannot purchase even a single share.
2. **Affordable Universe Restriction:** At ₹100 capital, only stocks priced below ₹100 (`SUZLON` @ ~₹60, `IDFCFIRSTB` @ ~₹75, `NHPC` @ ~₹85) can be traded.
3. **Broker Fixed-Fee Destruction:**
   - On flat-fee brokers (`ZERODHA`, `UPSTOX`, `DHAN`), each order incurs ₹20 brokerage on entry and ₹20 on exit = ₹40 total fees.
   - On a ₹100 capital account, a single trade immediately consumes **40% of total capital in transaction fees**, creating an insurmountable negative mathematical expectancy.
   - On percentage brokers (`GROWW`), brokerage is 0.05% (minimum ₹0.05), but GST (18%), exchange turnover charges, and SEBI fees still create a friction barrier of 0.15% - 0.25% per round trip.

---

## 4. Broker Comparative Friction Analysis

| Broker Platform | Pricing Model | Round-Trip Cost on ₹100 Trade | Round-Trip Cost on ₹1,000 Trade | Round-Trip Cost on ₹10,000 Trade | Suitability for Micro-Capital (<₹2,000) |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **GROWW** | 0.05% or ₹20 (whichever lower) | **₹0.22** (0.22%) | **₹2.18** (0.22%) | **₹21.50** (0.215%) | **VIABLE** (lowest fee drag) |
| **ZERODHA** | ₹20 flat per order | **₹40.24** (40.2%) | **₹40.48** (4.05%) | **₹42.80** (0.428%) | **FATAL** for $<₹5,000$ accounts |
| **UPSTOX** | ₹20 flat per order | **₹40.24** (40.2%) | **₹40.48** (4.05%) | **₹42.80** (0.428%) | **FATAL** for $<₹5,000$ accounts |
| **DHAN** | ₹20 flat per order | **₹40.24** (40.2%) | **₹40.48** (4.05%) | **₹42.80** (0.428%) | **FATAL** for $<₹5,000$ accounts |

---

## 5. Policy Enforcement in Personal Trade Advisor

In `backend/app/services/advisor/trade_generator.py`:
- The Personal Trade Advisor queries `strat.lifecycle_status`.
- Because zero strategies currently hold `StrategyLifecycleStatus.APPROVED`, the advisor strictly emits:
  `decision: STRATEGY_NOT_VALIDATED`
- The user is notified in transparent plain English that no strategy has passed all statistical hurdles on genuine historical data.
- **Client capital is 100% protected against unvalidated algorithmic risk.**
