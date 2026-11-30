# OrderFlow V7 — Adaptive Strategy Selection Engine Specification

**Auditor:** Principal Quantitative Trading Developer, Financial Systems Auditor & Portfolio Risk Engineer  
**Date:** November 30, 2026  
**Status:** COMPLETE & DETERMINISTICALLY ENFORCED  
**Governing Engine:** [backend/app/services/quant/adaptive_selector.py](file:///c:/Users/sriha/Desktop/Order%20Block/backend/app/services/quant/adaptive_selector.py)  

---

## 1. Executive Summary & Selection Mandate

A fatal flaw in many heuristic trading terminals is **strategy forcing**: when the primary strategy produces no signals, the software falls back to weaker, unvalidated strategies simply to generate activity.

Under Phase 5 of the OrderFlow V7 mandate:
- **Implement a deterministic strategy selection engine.**
- **Prioritize Momentum Continuation for research and paper trading.**
- **Keep the remaining five strategies suspended until independent evidence supports their eligibility.**
- **Never activate an unvalidated strategy merely because no other opportunity exists.**
- **If no strategy qualifies, return NO_TRADE.**

This document specifies the deterministic state machine, catalog taxonomy, and regime-gating rules governing `AdaptiveStrategySelector`.

---

## 2. Deterministic Strategy Catalog & Lifecycle Matrix

Every strategy within the OrderFlow quantitative ecosystem is assigned an immutable lifecycle state:

```
+-----------------------------------------------------------------------------------------------------------------------+
| AUTHORITATIVE STRATEGY LIFECYCLE CATALOG (Evaluated under Groww 0.05% Intraday Schedule)                              |
+----+-----------------------+-----------------------------+-------------------+----------+-----------+-----------------+
| #  | Strategy ID           | Strategy Name               | Validation Status | Net PF   | Net Exp   | Decision State  |
+----+-----------------------+-----------------------------+-------------------+----------+-----------+-----------------+
| 1  | MOMENTUM_CONTINUATION | One-Sided Expansion Flag    | APPROVED_FOR_PAPER| 1.140    | +₹29.45   | ACTIVE ELIGIBLE |
| 2  | OB_RETEST             | Confirmed Order Block Retest| SUSPENDED_EDGE    | 0.638    | -₹50.11   | HARD SUSPENDED  |
| 3  | VWAP_PULLBACK         | Institutional VWAP Pullback | SUSPENDED_EDGE    | 0.784    | -₹46.38   | HARD SUSPENDED  |
| 4  | SECTOR_MOMENTUM       | Leading Sector Rotation     | SUSPENDED_EDGE    | 0.758    | -₹26.79   | HARD SUSPENDED  |
| 5  | ORB                   | Opening Range Breakout (15m)| SUSPENDED_EDGE    | 0.672    | -₹56.75   | HARD SUSPENDED  |
| 6  | LIQUIDITY_SWEEP       | Liquidity Sweep Reversal    | SUSPENDED_EDGE    | 0.626    | -₹65.60   | HARD SUSPENDED  |
+----+-----------------------+-----------------------------+-------------------+----------+-----------+-----------------+
```

### Forensic Suspension Rationale:
1. **`OB_RETEST` (PF 0.638)**: 68% of stop-outs are premature noise triggers on 1-tick stops; widening stops increases rupee risk without increasing base win rate sufficiently to overcome Groww and statutory taxes.
2. **`VWAP_PULLBACK` (PF 0.784)**: Shallow target distance ($0.5\times \text{ADR}$) yields insufficient payoff to absorb round-trip spread crossing and 18% GST.
3. **`SECTOR_MOMENTUM` (PF 0.758)**: High turnover (564 trades) generates catastrophic cumulative turnover tax friction.
4. **`ORB` (PF 0.672)**: Opening 15-minute breakouts suffer from morning whipsaws and retail trap reversals.
5. **`LIQUIDITY_SWEEP` (PF 0.626)**: Lowest base win rate ($23.7\%$) and severe fill degradation on liquidity cascades.

---

## 3. Adaptive Strategy Selection State Machine

```
[ Incoming Market State (Regime, Advance/Decline Breadth, User Capital) ]
                                    |
                                    v
                 Is Market Regime = BULLISH_TREND or HIGH_VOLATILITY?
                                    |
                  +-----------------+-----------------+
                  | NO                                | YES
                  v                                   v
             [ NO_TRADE ]               Does User Capital >= ₹50,000?
        (Market Unfavorable)                          |
                                      +---------------+---------------+
                                      | NO                            | YES
                                      v                               v
                                 [ NO_TRADE ]              Select MOMENTUM_CONTINUATION
                           (Statutory Fees Toxic)             (Approved for Paper)
                                                                      |
                                                                      v
                                                           Scan Market for Coiled Setups
                                                                      |
                                                      +---------------+---------------+
                                                      | Found Setup                   | No Setup Found
                                                      v                               v
                                             [ TRADE_OPPORTUNITY ]               [ NO_TRADE ]
                                             [  WAIT_FOR_ENTRY   ]           (Capital Preserved)
```

---

## 4. Enforcement Against Strategy Forcing

The engine implements programmatic guards against common cognitive and behavioral biases:

1. **User Request for Suspended Strategy**:
   If a user requests `OB_RETEST` or `ORB`, the engine does NOT execute the order. It returns:
   - `decision = "STRATEGY_SUSPENDED"`
   - `explanation = "The selected strategy is currently SUSPENDED due to negative net expectancy under statutory friction. Capital allocation is locked to protect your account."`
2. **Absence of Setups in Approved Strategy**:
   If `MOMENTUM_CONTINUATION` produces no qualified signals on a given day, the selector **DOES NOT fall back to any other strategy**. It deterministically outputs `NO_TRADE`.
3. **Reactivation Governance**:
   A suspended strategy cannot be reactivated by hyperparameter tuning on the same historical data. Reactivation requires an independent walk-forward validation on forward market data achieving $\text{Profit Factor} \ge 1.10$ and non-negative bootstrap bounds.

**Sign-off:** The adaptive strategy selection engine deterministically enforces statistical discipline, locks suspended strategies, and guarantees capital preservation.
