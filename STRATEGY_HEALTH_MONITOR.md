# OrderFlow V7 — Continuous Strategy Health & Deterioration Monitor

**Auditor:** Principal Quantitative Trading Developer & Portfolio Risk Engineer  
**Date:** November 30, 2026  
**Status:** COMPLETE & INDEPENDENTLY MONITORED  
**Governing Engine:** [backend/app/services/quant/health_monitor.py](file:///c:/Users/sriha/Desktop/Order%20Block/backend/app/services/quant/health_monitor.py)  
**API Endpoint:** `/api/v1/advisor/health`  

---

## 1. Executive Summary & Health Monitoring Mandate

Even statistically validated trading strategies suffer from **alpha decay**: market microstructure shifts, competitor crowding, and regulatory changes gradually erode profitability over time.

Under Phase 9 of the OrderFlow V7 mandate:
- **Implement continuous real-time performance evaluation.**
- **Monitor rolling net expectancy, profit factor, drawdown, consecutive losses, and execution slippage.**
- **Automatically trip circuit breakers and suspend strategies when predefined deterioration thresholds are breached.**
- **Prohibit automated curve-fitting and reactivation using the same failed evaluation data.**
- **Require independent out-of-sample revalidation prior to reinstatement.**

This report documents the operational specifications, alert triggers, and circuit-breaker protocols of `StrategyHealthMonitor`.

---

## 2. Real-Time Health Telemetry Schema

The health monitor tracks rolling telemetry across a sliding window of 30 closed trades:

```
+---------------------------------------------------------------------------------------------------+
| REAL-TIME TELEMETRY MONITORING MATRIX                                                             |
+--------------------------+-----------------------+---------------------+--------------------------+
| Health Indicator         | Healthy Baseline      | Warning Level       | Critical Circuit Breaker |
+--------------------------+-----------------------+---------------------+--------------------------+
| Rolling Profit Factor    | >= 1.10               | 0.90 to 1.09        | < 0.85 (AUTO-SUSPEND)    |
| Rolling Win Rate %       | 40.0% to 48.0%        | 30.0% to 39.9%      | < 25.0% (AUTO-SUSPEND)   |
| Rolling Net Expectancy   | > +₹20.00/trade       | ₹0.00 to +₹19.99    | < ₹0.00 (Fee Drag Halt)  |
| Portfolio Drawdown %     | < 5.0%                | 5.0% to 9.9%        | >= 10.0% (EMERGENCY HALT)|
| Consecutive Losses       | <= 5 trades           | 6 to 8 trades       | >= 9 trades (AUTO-HALT)  |
| Average Realized Slip    | <= 1.5 ticks (₹0.075) | 1.6 to 3.0 ticks    | > 3.0 ticks (THROTTLE)   |
+--------------------------+-----------------------+---------------------+--------------------------+
```

---

## 3. Automated Circuit Breakers & Response Protocol

```
[ Incoming Closed Trade Telemetry ]
                 |
                 v
+-------------------------------------------------------+
| Does Rolling PF < 0.85 OR Drawdown >= 10.0%           |
| OR Consecutive Losses >= 9?                           |
+-------------------------------------------------------+
                 |
       +---------+---------+
       | YES               | NO
       v                   v
[ CRITICAL_SUSPENDED ]   Is Average Slippage > 3.0 Ticks?
- Execution Halted                  |
- Strategy Locked         +---------+---------+
- Alert Dispatched        | YES               | NO
                          v                   v
             [ YELLOW_THROTTLED ]   [ HEALTHY_OPERATIONAL ]
             - Position Sizing -50% - Standard Execution
             - Order Slicing Active - 1.0% Equity Risk
```

### 3.1 Severity Levels and Actions
1. **Level 1: HEALTHY_OPERATIONAL**
   - Telemetry conforms to historical Monte Carlo expectations.
   - Sizing: Standard 1.0% equity risk per trade.
2. **Level 2: YELLOW_WARNING_THROTTLED**
   - Triggered by elevated slippage ($> 3.0$ ticks) or drawdown between $5.0\%$ and $9.9\%$.
   - Sizing: Automatically halved to **$0.5\%$ equity risk per trade**.
   - Entry orders require TWAP slicing across multiple bars.
3. **Level 3: CRITICAL_SUSPENDED**
   - Triggered by rolling $\text{PF} < 0.85$, drawdown $\ge 10.0\%$, or 9 consecutive losses.
   - Sizing: Zero. New trade generation is immediately **halted**.
   - Strategy is locked and transitions to `SUSPENDED_ALPHA_DECAY`.

---

## 4. Revalidation & Reactivation Governance

When a strategy is suspended by the health monitor:
- **Strict Prohibition**: The software is programmatically barred from re-optimizing parameters on the failed data and reactivating itself.
- **Revalidation Protocol**:
  1. Root-cause forensic audit must identify whether failure was caused by market regime transitions, broker fee changes, or execution latency.
  2. The candidate model must be calibrated on a distinct, non-overlapping historical window.
  3. The model must complete a new 60-day paper-testing forward sequence with an independent out-of-sample $\text{Profit Factor} \ge 1.10$.

**Sign-off:** The continuous health monitor eliminates manual oversight lag, provides programmatic capital preservation, and ensures degraded models are halted autonomously.
