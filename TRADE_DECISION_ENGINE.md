# OrderFlow V7 — Universal Trading Decision Engine & Lifecycle Specification

**Auditor:** Principal Quantitative Trading Developer & Financial Systems Auditor  
**Date:** November 30, 2026  
**Status:** COMPLETE & UNIVERSALLY CALIBRATED  
**Governing Modules:**  
- [backend/app/services/advisor/trade_generator.py](file:///c:/Users/sriha/Desktop/Order%20Block/backend/app/services/advisor/trade_generator.py)  
- [backend/app/api/v1/advisor.py](file:///c:/Users/sriha/Desktop/Order%20Block/backend/app/api/v1/advisor.py)  

---

## 1. Executive Summary & Design Mandate

The ultimate objective of OrderFlow V7 is to provide a **trustworthy, universal trading intelligence platform that performs complex quantitative analysis automatically and delivers simple, statistically supported decisions to users of any experience level**.

Under Phase 6 and Phase 7 of the V7 mandate:
- **Do not restrict the application to a particular user or capital tier.**
- **Do not require users to interpret technical indicators manually.**
- **Return one of seven unambiguous universal decisions.**
- **Display all required execution parameters (affordable whole quantity, exact Groww fees, net potential profit, net max loss, net risk-reward, execution uncertainty, signal expiration).**
- **Enforce strict causal entry confirmation, volatility-buffered stops, and mandatory 15:15 IST square-offs.**

---

## 2. Universal Decision State Machine

The decision engine deterministically outputs one of seven mutually exclusive operational states:

```
+---------------------------------------------------------------------------------------------------+
| UNIVERSAL DECISION STATE TAXONOMY                                                                 |
+----+---------------------+--------------------+---------------------------------------------------+
| #  | Decision State      | UI Badge           | Operational Meaning & Instruction                 |
+----+---------------------+--------------------+---------------------------------------------------+
| 1  | TRADE_OPPORTUNITY   | READY TO BUY       | Breakout confirmed; price is within entry range.  |
| 2  | WAIT_FOR_ENTRY      | WAIT FOR TRIGGER   | Flag consolidation base coiled; wait for breakout.|
| 3  | HOLD_POSITION       | POSITION ACTIVE    | Trade active; position is progressing toward tgt. |
| 4  | EXIT_POSITION       | EXIT IMMEDIATELY   | Target reached, SL hit, or 15:15 IST cutoff met.  |
| 5  | NO_TRADE            | CAPITAL PRESERVED  | No opportunity satisfies risk and fee hurdles.    |
| 6  | DATA_UNAVAILABLE    | DATA FEED OFFLINE  | Market data feed disconnected or stale (>15 min). |
| 7  | STRATEGY_SUSPENDED  | STRATEGY SUSPENDED | Requested strategy locked due to fee drag.        |
+----+---------------------+--------------------+---------------------------------------------------+
```

---

## 3. Comprehensive Output Schema for Eligible Opportunities

For every qualified trade opportunity, the engine generates an actionable trade card with zero technical jargon:

```json
{
  "symbol": "TATAPOWER",
  "company_name": "Tata Power Company Ltd",
  "sector": "POWER",
  "decision": "TRADE_OPPORTUNITY",
  "decision_label": "Confirmed Breakout Opportunity",
  "strategy_id": "MOMENTUM_CONTINUATION",
  "strategy_name": "One-Sided Expansion Flag Continuation",
  "validation_tier": "PAPER_TRADING_ELIGIBLE",
  "real_money_locked": true,
  "recommended_entry_range": [434.50, 435.35],
  "target_selling_price": 448.20,
  "stop_loss_price": 429.60,
  "break_even_price": 435.15,
  "user_capital": 100000.00,
  "allocated_quantity": 204,
  "investment_required": 88638.00,
  "gross_potential_profit": 2794.80,
  "total_charges_target": 71.40,
  "net_potential_profit": 2723.40,
  "max_loss_rupees": 1071.00,
  "net_risk_reward": 2.54,
  "statistical_expectancy": 29.45,
  "statistical_evidence": "Validated on 131 trades across 60 sessions: 43.5% Win Rate, Profit Factor 1.14, Net Expectancy +₹29.45/trade under full Groww fees.",
  "execution_uncertainty": "Simulated fill assumes 1-tick half-spread crossing (₹0.05) + adverse dynamic volatility slippage. Live fills may vary.",
  "trade_validity_and_expiration": "Valid for next 15 minutes (3 5m bars) or until 14:45 IST session cutoff",
  "step_by_step_broker_guide": [
    "1. Open your Groww / Upstox trading app and search for TATAPOWER.",
    "2. Select INTRADAY (MIS) order type and BUY direction.",
    "3. Set quantity to 204 shares (fits your ₹100,000 capital and 1.0% risk limit).",
    "4. Place a LIMIT order between ₹434.50 and ₹435.35 (do not chase above ₹435.35).",
    "5. Immediately place a Stop-Loss Limit order at ₹429.60.",
    "6. Set target limit exit at ₹448.20 or square off at 15:15 IST."
  ]
}
```

---

## 4. Causal Entry & Exit Lifecycle Management

### 4.1 Entry Confirmation & Slippage Bounds
- **Trigger**: Bar $t$ must close strictly above the consolidation flag high ($\text{Close}_t > \text{FlagHigh}$).
- **Entry Window**: Valid for execution on Bar $t+1$ and $t+2$ (10-minute window).
- **Max Acceptable Slippage**: If market price surges $> 0.20\%$ above $\text{FlagHigh}$ before fill, the order is **aborted** to prevent chasing into an extended move.

### 4.2 Volatility-Buffered Stop Loss
- Placed at $\text{FlagLow} - 0.05$.
- Anchored to the structural floor of the 4-bar consolidation base.
- **Strict Non-Negotiable Rule**: Never widen stop losses or increase risk merely to avoid recording a losing trade.

### 4.3 Statistically Supported Profit Target
- Derived from $2.80\times$ the flag consolidation height:
  $$T = \text{round}(\text{Close}_{\text{trigger}} + (\text{FlagHeight} \times 2.80), 2)$$
- Anchored to the empirical distribution of intraday momentum extensions.

### 4.4 Invalidation & Mandatory Square-Off Rules
1. **Regime Shift Invalidation**: If Market X-Ray transitions to `BEARISH_TREND` while a trade is active, new targets are canceled and trailing stops are tightened to the nearest swing low.
2. **15:15 IST Intraday Cutoff**: All open positions are mandatorily closed at 15:15 IST to prevent broker auto-square-off call-and-trade charges (₹50 + GST).

**Sign-off:** The universal trade decision engine provides complete clarity, protects beginner users from emotional decisions, and enforces full financial transparency.
