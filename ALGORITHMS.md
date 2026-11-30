# OrderFlow Quantitative Algorithms & Mathematical Specifications

---

### 1. Historical Baseline & Excursion Normalization

#### 1.1 Average Daily Range ($ADR_{50}$)
The historical baseline standardizes intraday movement across volatile and slow-moving equities.
- Period: $M = 35$ completed trading sessions ($\approx 50$ calendar days).
- Daily Range:
  $$Range_d = High_d - Low_d$$
- Frozen Average Daily Range ($ADR$):
  $$ADR_{symbol} = \frac{1}{M} \sum_{d=1}^{M} Range_d$$
- *Integrity Rule:* The daily $ADR$ is computed prior to market open (09:15 IST) using completed daily candles up to session $T-1$. It remains immutable throughout the intraday session.

#### 1.2 Intraday Excursions from Session Open
For any timestamp $t$ within the current session where the opening price is $Open_{today}$:
- Maximum Favorable Excursion Upwards ($E_{up}$):
  $$E_{up}(t) = High(t) - Open_{today}$$
- Maximum Favorable Excursion Downwards ($E_{down}$):
  $$E_{down}(t) = Open_{today} - Low(t)$$

#### 1.3 Asymmetry Rule (The 2:1 Dominance Filter)
A stock is considered clean and directional if its excursion in the primary direction exceeds twice the excursion in the counter direction:
- **Bullish Dominance Condition:**
  $$E_{up}(t) > 2 \times E_{down}(t) \quad \text{and} \quad E_{up}(t) > 0$$
- **Bearish Dominance Condition:**
  $$E_{down}(t) > 2 \times E_{up}(t) \quad \text{and} \quad E_{down}(t) > 0$$
- If neither condition is satisfied, the stock is categorized as **CHOPPY** ($Score = 0$) and disqualified from directional ranking.

#### 1.4 Normalized Directional Strength Score
For stocks satisfying the dominance condition:
- **Bullish Directional Strength ($DS_{bull}$):**
  $$DS_{bull}(t) = \frac{High(t) - Open_{today}}{ADR_{symbol}}$$
- **Bearish Directional Strength ($DS_{bear}$):**
  $$DS_{bear}(t) = \frac{Open_{today} - Low(t)}{ADR_{symbol}}$$

#### 1.5 60-Second Universe Ranking & Pick Selection
Every 60 seconds across all $N \approx 185$ eligible F&O tickers:
1. Filter tickers into Bullish ($DS_{bull} > 0$), Bearish ($DS_{bear} > 0$), and Choppy.
2. Sort Bullish universe descending by $DS_{bull}$ to form the **Bullish Top 20 Contenders**.
3. Sort Bearish universe descending by $DS_{bear}$ to form the **Bearish Top 20 Contenders**.
4. Compute Whole-Universe Percentile Rank ($P$):
   $$P_i = \frac{\text{Rank}_i - 1}{N - 1} \times 100\%$$
5. **Top 3 Daily Picks Selection Rule:**
   - Iterate through top contenders.
   - Select candidate $i$ iff:
     - Sector of candidate $i$ has not already been selected in this direction (enforces sector diversification).
     - Candidate $i$ has no active earnings or high-impact corporate announcements on current session date ($EventRisk = False$).
   - Stop when exactly 3 picks are selected for Bullish and 3 for Bearish.

---

### 2. Smart Money Structure & Order Block Detection

#### 2.1 Confirmed 5-Minute Swing Extremes (Fractals)
To prevent look-ahead bias, swing points are identified strictly using completed 5-minute candles with window $k = 2$:
- **Swing High at bar $i$** is confirmed at the close of bar $i+2$ if and only if:
  $$High_i > High_{i-1} \quad \text{and} \quad High_i > High_{i-2} \quad \text{and} \quad High_i > High_{i+1} \quad \text{and} \quad High_i > High_{i+2}$$
- **Swing Low at bar $i$** is confirmed at the close of bar $i+2$ if and only if:
  $$Low_i < Low_{i-1} \quad \text{and} \quad Low_i < Low_{i-2} \quad \text{and} \quad Low_i < Low_{i+1} \quad \text{and} \quad Low_i < Low_{i+2}$$

#### 2.2 Break of Structure (BoS)
- **Bullish Break of Structure ($BoS_{bull}$):** Occurs at completed 5-minute bar $j$ when the candle close decisively breaks above the most recent active Swing High:
  $$Close_j > SwingHigh_{prior}$$
- **Bearish Break of Structure ($BoS_{bear}$):** Occurs at completed 5-minute bar $j$ when the candle close breaks below the most recent active Swing Low:
  $$Close_j < SwingLow_{prior}$$

#### 2.3 Displacement & Fair Value Gap (FVG)
A Break of Structure is validated as institutional if accompanied by strong displacement:
- **Displacement:** Body size $|Close_j - Open_j| \ge 1.5 \times ATR_{14}(5m)$.
- **Bullish FVG:** Between bar $j-2$ and bar $j$, if $Low_j > High_{j-2}$. The gap zone is $[High_{j-2}, Low_j]$.
- **Bearish FVG:** Between bar $j-2$ and bar $j$, if $High_j < Low_{j-2}$. The gap zone is $[High_j, Low_{j-2}]$.

#### 2.4 Order Block Boundaries & Retest States
- **Bullish Order Block:** The last down-close candle (where $Close_m < Open_m$) prior to the upward displacement that triggered $BoS_{bull}$.
  - Zone Upper Boundary: $High_{OB} = High_m$
  - Zone Lower Boundary: $Low_{OB} = Low_m$
  - Zone Entry Level ($Z$): $Z = High_{OB}$
  - Invalidation Level ($S_1$): $S_1 = Low_{OB} - \max(0.05\% \times Z, ₹0.10)$
- **Bearish Order Block:** The last up-close candle (where $Close_m > Open_m$) prior to the downward displacement that triggered $BoS_{bear}$.
  - Zone Upper Boundary: $High_{OB} = High_m$
  - Zone Lower Boundary: $Low_{OB} = Low_m$
  - Zone Entry Level ($Z$): $Z = Low_{OB}$
  - Invalidation Level ($R_1$): $R_1 = High_{OB} + \max(0.05\% \times Z, ₹0.10)$
- **Lifecycle States:**
  1. `UNTESTED`: Price traded above $Z$ without re-entering the zone.
  2. `RETESTED`: Current price is within $[Low_{OB}, High_{OB}]$ (Active entry window).
  3. `INVALIDATED`: Price closed beyond $S_1$ (Bullish) or beyond $R_1$ (Bearish).

---

### 3. Liquidity Levels & Multi-Target Formulation

#### 3.1 Bullish Setup Targets
- **$Z$ (Zone Entry):** $High_{OB}$
- **$S_1$ (Invalidation / Stop Loss):** $Low_{OB} - \text{buffer}$
- **$S_2$ (Deeper Structural Support):** Prior Swing Low preceding the Order Block.
- **$R_1$ (Target 1 - First Liquidity Pool):** The nearest unswept 5m swing high above $Z$.
- **$R_2$ (Target 2 - Primary Objective):** Session High or First 15m Opening Range High ($ORH$).
- **$R_3$ (Target 3 - Extended Target):** $Z + 1.618 \times |Z - S_1|$ (Fibonacci liquidity projection).
- **$R_4$ (Target 4 - Major Daily Liquidity):** Previous Day High ($PDH$) or major daily resistance.

#### 3.2 Bearish Setup Targets
- **$Z$ (Zone Entry):** $Low_{OB}$
- **$R_1$ (Invalidation / Stop Loss):** $High_{OB} + \text{buffer}$
- **$R_2$ (Deeper Structural Resistance):** Prior Swing High preceding the Order Block.
- **$S_1$ (Target 1 - First Liquidity Pool):** Nearest unswept 5m swing low below $Z$.
- **$S_2$ (Target 2 - Primary Objective):** Session Low or First 15m Opening Range Low ($ORL$).
- **$S_3$ (Target 3 - Extended Target):** $Z - 1.618 \times |R_1 - Z|$.
- **$S_4$ (Target 4 - Major Daily Liquidity):** Previous Day Low ($PDL$) or major daily support.

#### 3.3 Gross Risk-to-Reward Ratio ($Gross\text{ }RR$)
Computed using the primary Target 2 ($R_2$ or $S_2$):
- Bullish:
  $$Gross\text{ }RR = \frac{R_2 - Z}{Z - S_1}$$
- Bearish:
  $$Gross\text{ }RR = \frac{Z - S_2}{R_1 - Z}$$

---

### 4. Brokerage, Taxes & Tick Break-Even Engine (Groww Model)

#### 4.1 Order-Level Fee Schedule for Equity Intraday
For trade quantity $Q$, Buy Price $P_{buy}$, and Sell Price $P_{sell}$:
- **Turnover:**
  $$\text{Turnover}_{buy} = Q \times P_{buy}, \quad \text{Turnover}_{sell} = Q \times P_{sell}, \quad \text{Turnover}_{total} = \text{Turnover}_{buy} + \text{Turnover}_{sell}$$
- **Groww Brokerage:**
  $$\text{Brok}_{buy} = \min(₹20, 0.05\% \times \text{Turnover}_{buy})$$
  $$\text{Brok}_{sell} = \min(₹20, 0.05\% \times \text{Turnover}_{sell})$$
  $$\text{Brokerage}_{total} = \text{Brok}_{buy} + \text{Brok}_{sell}$$
- **Securities Transaction Tax (STT):**
  $$\text{STT} = \text{round}(0.025\% \times \text{Turnover}_{sell})$$
- **NSE Exchange Transaction Charges:**
  $$\text{ExchangeFee} = 0.00297\% \times \text{Turnover}_{total}$$
- **SEBI Turnover Charges:**
  $$\text{SEBIFee} = \frac{₹10}{10,000,000} \times \text{Turnover}_{total} = 0.0001\% \times \text{Turnover}_{total}$$
- **NSE Investor Protection Fund Trust (IPFT):**
  $$\text{IPFT} = 0.0001\% \times \text{Turnover}_{total}$$
- **Goods and Services Tax (GST 18%):**
  $$\text{GST} = 18\% \times (\text{Brokerage}_{total} + \text{ExchangeFee} + \text{SEBIFee} + \text{IPFT})$$
- **Stamp Duty (State levy on Buy only):**
  $$\text{StampDuty} = \text{round}(0.003\% \times \text{Turnover}_{buy})$$
- **Total Regulatory & Brokerage Costs:**
  $$\text{TotalCharges} = \text{Brokerage}_{total} + \text{STT} + \text{ExchangeFee} + \text{SEBIFee} + \text{IPFT} + \text{GST} + \text{StampDuty}$$

#### 4.2 Break-Even Price Calculation
Break-even price $P_{BE}$ is the selling price where Gross Profit exactly equals Total Charges:
$$(P_{BE} - P_{entry}) \cdot Q = \text{TotalCharges}(P_{entry}, P_{BE}, Q)$$
Using tick-size rounding for NSE cash equity ($\text{tick} = ₹0.05$):
$$P_{BE} = \left\lceil \frac{P_{entry} + \frac{\text{TotalCharges}(P_{entry}, P_{entry}, Q)}{Q}}{0.05} \right\rceil \times 0.05$$

---

### 5. Personal Intraday Trade Advisor: Optimization & Decision Engine

#### 5.1 Capital & Risk Allocation Model
Given:
- User Available Capital: $C$ (e.g. ₹1,000)
- Risk Percentage Per Trade: $Risk\% = 1.0\%$
- Risk Budget: $R_{budget} = C \times Risk\%$ (e.g. ₹10.00)
- Recommended Entry Price: $P_{entry} = Z$
- Stop-Loss Price: $P_{SL} = S_1$
- Expected Slippage: $\Delta_{slip} = 0.05\% \times P_{entry}$

Calculate whole-share constraints:
1. **Capital-Limited Quantity ($Q_{cap}$):**
   $$Q_{cap} = \left\lfloor \frac{C}{P_{entry} + \Delta_{slip}} \right\rfloor$$
2. **Risk-Limited Quantity ($Q_{risk}$):**
   $$\text{RiskPerShare} = (P_{entry} - P_{SL}) + 2 \times \Delta_{slip} + \frac{\text{TotalCharges}_{SL}}{Q_{test}}$$
   $$Q_{risk} = \left\lfloor \frac{R_{budget}}{\text{RiskPerShare}} \right\rfloor$$
3. **Allocated Whole Shares ($Q$):**
   $$Q = \min(Q_{cap}, Q_{risk})$$

#### 5.2 Net Risk-to-Reward Ratio ($Net\text{ }RR$)
For Target Price $P_{target} = R_2$:
$$\text{Gross Profit} = (P_{target} - P_{entry}) \times Q$$
$$\text{Net Profit} = \text{Gross Profit} - \text{TotalCharges}_{target} - (2 \times \Delta_{slip} \times Q)$$
$$\text{Estimated SL Cost} = (P_{entry} - P_{SL}) \times Q + \text{TotalCharges}_{SL} + (2 \times \Delta_{slip} \times Q)$$
$$Net\text{ }RR = \frac{\text{Net Profit}}{\text{Estimated SL Cost}}$$

#### 5.3 Deterministic "NO TRADE" Decision Tree
A recommendation is marked `NO TRADE` if ANY of the following rules trigger:
1. **Capital Ineligibility:** $Q < 1$ (Available capital cannot purchase 1 full share).
2. **Negative Net Yield:** $\text{Net Profit} \le 0$ (Transaction charges exceed potential price gain).
3. **Sub-Hurdle Risk/Reward:** $Net\text{ }RR < 1.5$ (Fails the minimum hurdle).
4. **Invalid Market Timing:** Current session time $> 14:45$ IST (Mandatory intraday square-off approach).
5. **Event Risk:** Stock has quarterly earnings announcement today.
6. **Choppy Structure:** Stock fails 2:1 excursion dominance or lacks an active retest.

When `NO TRADE` is returned, the engine generates an explicit diagnosis:
- `REASON_INSUFFICIENT_CAPITAL`: e.g. "Stock price ₹1,850.00 exceeds user capital of ₹1,000.00."
- `REASON_CHARGES_EXCEED_GAIN`: e.g. "Gross gain ₹8.00 eaten up by ₹12.50 in brokerage and STT."
- `REASON_LOW_NET_RR`: e.g. "Net R:R of 1.12 is below minimum requirement of 1.50."
