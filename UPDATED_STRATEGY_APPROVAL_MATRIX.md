# OrderFlow V5 — Updated Strategy Approval & Validation Matrix

**Auditor:** Principal Quantitative Researcher & Financial Systems Auditor  
**Audit Date:** November 30, 2026  
**Governing Standard:** Institutional Quantitative Risk & Statistical Gate Policy

---

## 1. Quantitative Approval Gate Criteria

Under non-negotiable quantitative standards, a strategy may **only** be approved for live capital deployment if it independently satisfies **all six** statistical hurdles simultaneously:

1. **Trade Sample Size Hurdle:** Minimum of $\ge 30$ closed trades in the isolated out-of-sample evaluation window.
2. **Out-of-Sample Profit Factor Hurdle:** $PF_{\text{OOS}} \ge 1.10$ under full realistic execution costs and slippage.
3. **Net Expectancy Hurdle:** Average Net P&L per trade $E_{\text{net}} > ₹0.00$ after Groww brokerage, STT, GST, and exchange fees.
4. **Friction Stress-Test Hurdle:** Net P&L must remain positive under $1.5\times$ simulated execution friction (1.5x slippage, 1.5x fees).
5. **Drawdown Hurdle:** Peak-to-trough historical drawdown $\le 20.0\%$ of account equity.
6. **No Artificial Overfitting or Future Leakage:** Zero lookahead bias, point-in-time causal indicators, discrete whole-share accounting.

---

## 2. Updated Strategy Approval Matrix

| Strategy ID | Strategy Name | Sample Size ($N_{\text{OOS}}$) | Out-of-Sample PF | Out-of-Sample Net Expectancy | Cost Stress 1.5x Net P&L | Max Drawdown % | Quantitative Approval Gate Status | Recommended Lifecycle Status |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :--- |
| **MOMENTUM_CONTINUATION** | One-Sided Expansion Continuation | 18 | **1.97** | **+₹170.58** | **+₹17,986.74** | **3.80%** | **PENDING SAMPLE SIZE ($N < 30$)** | **PAPER_TRADING (STRONG ALPHA)** |
| **VWAP_PULLBACK** | Institutional VWAP Pullback | 78 | 0.79 | -₹49.72 | -₹22,102.54 | 17.83% | **REJECTED (Fee Erosion)** | **RESEARCH_IN_PROGRESS** |
| **SECTOR_MOMENTUM** | Leading Sector Follower | 86 | 0.97 | -₹2.74 | -₹28,603.93 | 19.73% | **REJECTED (Fee Drag on Micro Target)** | **RESEARCH_IN_PROGRESS** |
| **OB_RETEST** | Confirmed Order Block Retest | 114 | 0.62 | -₹53.25 | -₹30,155.30 | 21.46% | **REJECTED (Fixed-Tick Stop Out)** | **RESEARCH_IN_PROGRESS** |
| **ORB** | Opening Range Breakout | 58 | 0.66 | -₹60.80 | -₹17,315.57 | 13.84% | **REJECTED (Marginal Gross Edge)** | **RESEARCH_IN_PROGRESS** |
| **LIQUIDITY_SWEEP** | Liquidity Sweep & Reversal | 71 | 0.58 | -₹73.22 | -₹23,538.21 | 18.84% | **REJECTED (Friction Sensitive)** | **RESEARCH_IN_PROGRESS** |

---

## 3. Qualitative Assessment & Roadmap per Strategy

### 1. `MOMENTUM_CONTINUATION` (Status: `PAPER_TRADING`)
- **Strengths:** Outstanding out-of-sample profit factors of **1.28 to 1.97**; delivers **+₹45,357.69** net profit under realistic costs at ₹500k capital.
- **Pending Condition:** In rolling 30-day evaluation windows, trade count ($N = 18$) is just below the 30-trade minimum gate. 
- **Action:** Approved immediately for real-time **Paper Trading** on live feed. Deploy to live capital once multi-month out-of-sample trade count exceeds 30.

### 2. `VWAP_PULLBACK` (Status: `RESEARCH_IN_PROGRESS`)
- **Strengths:** Massive gross edge (**+₹49,420.90** gross profit under zero friction).
- **Weakness:** Target distances are currently too shallow to clear brokerage + STT on small share sizes.
- **Action:** Transition target formula from $+0.5\times \text{ADR}$ to $+1.25\times \text{ADR}$ to mirror the fee-compression geometry of `MOMENTUM_CONTINUATION`.

### 3. `OB_RETEST` (Status: `RESEARCH_IN_PROGRESS`)
- **Strengths:** Demonstrates high gross win rate ($35.2\%$) and positive gross profit factor ($1.50$) under zero cost.
- **Weakness:** Fixed ₹0.05 tick stops cause $68\%$ premature stops on standard market noise.
- **Action:** Implement $1.25\times \text{ATR}_{14}$ stop distance buffer.

### 4. `SECTOR_MOMENTUM` (Status: `RESEARCH_IN_PROGRESS`)
- **Strengths:** 52.2% gross win rate, high trade frequency.
- **Weakness:** Takes long trades during bearish market deterioration.
- **Action:** Enforce strict session advance/decline breadth gate ($\ge 55\%$) and relative sector flow filter ($\ge +0.50\%$).
