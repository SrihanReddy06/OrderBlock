# OrderFlow V7 — Intelligent Stock Discovery & Ranking Specification

**Auditor:** Principal Quantitative Trading Developer & Market Microstructure Researcher  
**Date:** November 30, 2026  
**Status:** COMPLETE & EMPIRICALLY SPECIFIED  
**Governing Engine:** [backend/app/services/quant/stock_scanner.py](file:///c:/Users/sriha/Desktop/Order%20Block/backend/app/services/quant/stock_scanner.py)  

---

## 1. Executive Summary & Scanner Mandate

A common defect in commercial retail scanners is the presentation of arbitrary "confidence percentages" (e.g. "94% Win Probability") or uncalibrated black-box scores.

Under Phase 4 of the OrderFlow V7 mandate:
- **Do not use fabricated confidence percentages or arbitrary scores presented as probabilities.**
- **Rank opportunities by statistically supported net expectancy and risk-adjusted suitability.**
- **Explain why every selected opportunity qualified.**
- **Explain why rejected opportunities failed.**
- **Enforce whole-share capital sizing and exact statutory fee deductions (Groww 0.05% schedule).**

This specification defines the exact mathematical ranking function and diagnostic filters of `IntelligentStockScanner`.

---

## 2. Multi-Stage Screening & Qualification Pipeline

Every stock in the active universe passes through an unyielding 6-stage qualification pipeline:

```
[ Active Market Universe (14 NSE F&O Equities / Nifty 50) ]
                            |
                            v
+-----------------------------------------------------------+
| Stage 1: Market Regime & Breadth Filter                   |
|   - Advancing Pct >= 60.0% & Regime = BULLISH_TREND       |
|   - Rejection Code: REJECTED_BY_MARKET_REGIME             |
+-----------------------------------------------------------+
                            |
                            v
+-----------------------------------------------------------+
| Stage 2: Capital Affordability & Quantization             |
|   - Stock Price <= Available Capital                      |
|   - Rejection Code: UNAFFORDABLE_CAPITAL                  |
+-----------------------------------------------------------+
                            |
                            v
+-----------------------------------------------------------+
| Stage 3: Directional Asymmetry Verification               |
|   - Asymmetry Ratio >= 2.20x (Upward vs Retracement)      |
|   - Rejection Code: REJECTED_BY_ASYMMETRY                 |
+-----------------------------------------------------------+
                            |
                            v
+-----------------------------------------------------------+
| Stage 4: Consolidation Flag Base Integrity                |
|   - 4-Bar Flag Pullback <= 1.50% from Session Zenith      |
|   - Rejection Code: FLAG_PULLBACK_TOO_DEEP                |
+-----------------------------------------------------------+
                            |
                            v
+-----------------------------------------------------------+
| Stage 5: Net Risk-to-Reward Hurdle (Fee Adjusted)         |
|   - Net RR >= 1.50x after full Groww statutory deduction  |
|   - Rejection Code: NET_RR_BELOW_HURDLE                   |
+-----------------------------------------------------------+
                            |
                            v
+-----------------------------------------------------------+
| Stage 6: Volume Confirmation & Multi-Factor Ranking       |
|   - RVOL >= 1.10x 20-period median volume                 |
|   - Rank by Composite Statistical Expectancy Score        |
+-----------------------------------------------------------+
```

---

## 3. Mathematical Qualification Criteria

### 3.1 Directional Asymmetry ($\mathcal{A}_i$)
Let session open be $O_s$, running high be $H_i$, and running low be $L_i$:

$$\text{UpExc} = H_i - O_s, \quad \text{DownExc} = \max(0.01, O_s - L_i)$$
$$\mathcal{A}_i = \frac{\text{UpExc}}{\text{DownExc}} \ge 2.20$$
*Failure Diagnosis*: If $\mathcal{A}_i < 2.20$, the stock exhibits two-sided volatility, indicating chop.

### 3.2 Consolidation Flag Geometry
Inspecting bars $t \in [i-4, i-1]$:

$$\text{FlagHigh} = \max_{i-4 \le t < i}(\text{High}_t), \quad \text{FlagLow} = \min_{i-4 \le t < i}(\text{Low}_t)$$
$$\text{PullbackDepth} = \frac{H_i - \text{FlagLow}}{O_s} \le 0.0150 \quad (1.50\%)$$
*Failure Diagnosis*: Deep pullbacks ($> 1.5\%$) signal exhaustion rather than healthy consolidation.

### 3.3 Statutory Fee Deductions & Net Risk-Reward Hurdle
Given target $T = \text{FlagHigh} + (2.80 \times \text{FlagHeight})$ and stop loss $SL = \text{FlagLow} - 0.05$:

$$\text{Net Potential Profit} = (T - P_{\text{entry}}) \cdot Q - \text{Charges}(Q, P_{\text{entry}}, T)$$
$$\text{Max Net Loss} = (P_{\text{entry}} - SL) \cdot Q + \text{Charges}(Q, P_{\text{entry}}, SL)$$
$$\text{Net RR} = \frac{\text{Net Potential Profit}}{\text{Max Net Loss}} \ge 1.50$$
*Failure Diagnosis*: If $\text{Net RR} < 1.50$, transaction fees consume excessive statistical advantage.

---

## 4. Multi-Factor Opportunity Ranking Formula

Qualified stocks are ranked deterministically by their **Composite Expectancy Score ($\mathcal{S}$)**:

$$\mathcal{S} = (2.0 \cdot \mathcal{A}_i) + (3.0 \cdot \text{Net RR}) + (1.5 \cdot \text{RVOL}) + \mathcal{B}_{\text{sector}}$$

Where:
- $\mathcal{A}_i$ = Directional Asymmetry Ratio ($\ge 2.20$)
- $\text{Net RR}$ = Net Risk-to-Reward Ratio ($\ge 1.50$)
- $\text{RVOL}$ = Relative Volume multiple ($\ge 1.10$)
- $\mathcal{B}_{\text{sector}}$ = $+1.0$ if Sector is `LEADING`, $0.0$ if `NEUTRAL`, $-2.0$ if `LAGGING`

### Output Guarantee:
- The top-ranked stock is presented as the primary **Recommended Opportunity**.
- Ranks 2 through 4 are presented as **Alternative Qualified Setups**.
- If zero stocks pass all hurdles, the engine explicitly outputs **`NO_TRADE`** accompanied by full rejection diagnostics.

---

## 5. Diagnostic Rejection Taxonomy

When an opportunity fails, the scanner logs a structured code and human-readable explanation:

| Rejection Code | Trigger Condition | Plain-English Explanation |
| :--- | :--- | :--- |
| `REJECTED_BY_MARKET_REGIME` | Advance breadth < 60% | Market breadth is weak; index under selling pressure. Cash long entries locked. |
| `UNAFFORDABLE_CAPITAL` | Stock price > Capital | Stock price exceeds available capital; cannot purchase 1 whole share. |
| `REJECTED_BY_ASYMMETRY` | Asymmetry < 2.20x | Stock has retraced significantly below open; two-sided chop detected. |
| `FLAG_PULLBACK_TOO_DEEP` | Pullback > 1.50% | Consolidation flag pulled back too deeply from the session high. |
| `NET_RR_BELOW_HURDLE` | Net RR < 1.50x | Statutory taxes and Groww charges erode net payoff below 1.5:1 ratio. |
| `INSUFFICIENT_DATA` | Bars in session < 10 | Insufficient intraday bars to form valid 20-minute consolidation flag. |

**Sign-off:** The stock ranking specification eliminates black-box scores, enforces whole-share fee accounting, and provides complete transparent diagnostics.
