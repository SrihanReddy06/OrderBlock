# OrderFlow V2: Product Functionality, Intelligence & Architectural Audit

**Document:** `PRODUCT_FUNCTIONALITY_AUDIT.md`  
**Date:** November 2026  
**Auditor / Architect:** Senior Quantitative Developer, Trading Strategy Researcher & Full-Stack Architect  
**Objective:** Complete diagnostic of disconnected features, technical gaps, user-experience barriers, and architectural disconnects across OrderFlow V1, establishing the implementation plan for OrderFlow V2.

---

## 1. Executive Diagnostic & Core Thesis

OrderFlow V1 successfully solved low-level market data integrity (purging pseudo-random floats, compiling Upstox V3 Protobuf schemas, mapping 218 F&O equities, correcting previous close % changes, and implementing exact Groww brokerage math). 

However, **OrderFlow V1 remains an assembly of isolated silos**:
- The **Market X-Ray** calculates breadth percentages in isolation but does not determine whether market conditions support or invalidate specific trading setups.
- **Sector Flow** highlights leading/lagging sectors decoratively; clicking a sector provides zero actionable stock setups or capital-aware candidate lists.
- The **Personal Trade Advisor** is treated as a manual calculator on a secondary tab rather than the central automated intelligence engine of the application.
- The **Strategy Engine** is hardcoded to a single setup (Bullish Order Block retest) with zero historical after-cost validation, missing 5 essential intraday strategies (ORB, VWAP Pullback, Liquidity Sweep, Momentum Continuation, Sector-Aligned Momentum).
- **Backtesting** returns hardcoded mock statistics (`24 trades, 16 wins`) rather than running genuine strategy logic across historical bar data.
- **Live Monitor** tracks prices in memory but lacks a guided step-by-step execution workflow for non-technical beginners.
- **Journal** contains static hardcoded sample records; completed monitor trades never persist to the journal or capital ledger.
- The **User Experience** is complex, forcing beginner users into technical jargon (BOS, FVG, ADR, OI) instead of plain-English conditional trade instructions.

---

## 2. Module-by-Module Disconnection Analysis

### A. Dependency & Architectural Disconnection
- **Current Flow:**
  - `page.tsx` renders 7 uncoordinated tabs: `terminal`, `xray`, `advisor`, `monitor`, `journal`, `backtest`, `diagnostics`.
  - Each tab calls independent endpoints without passing shared snapshot IDs or context.
- **Required Architecture:**
  $$\text{Market Data} \longrightarrow \text{Shared Market State} \longrightarrow \begin{pmatrix} \text{Market X-Ray (Regime)} \\ \text{Sector Flow (Rotation)} \\ \text{Stock Ranking \& Order Blocks} \end{pmatrix} \longrightarrow \text{Strategy Engine} \longrightarrow \text{Historical Validation} \longrightarrow \text{Capital/Risk Engine} \longrightarrow \text{Personal Trade Advisor} \longrightarrow \text{Guided Workflow} \longrightarrow \text{Live Monitor} \longrightarrow \text{Journal \& Ledger}$$

### B. Market X-Ray Engine (Defect: Decorative rather than Decision-Driving)
- **Current Defect:**
  - `compute_market_xray_and_sector_flow()` in `backend/app/services/quant/market_xray.py` only buckets stocks into $>+3\%, +1\%$ to $+3\%$, etc.
  - No Market Breadth Index, Advance-Decline Ratio, Volatility measure, or Cross-Sector Participation score.
  - Zero Market Regime classification (`BULLISH_TREND`, `BEARISH_TREND`, `RANGE_BOUND`, `HIGH_VOLATILITY`, `UNCERTAIN`).
  - Output is never fed into `PersonalTradeAdvisor.generate_plan()`. A long trade can be recommended in a market where 90% of equities are collapsing!
- **V2 Correction:**
  - Compute Advance-Decline Participation Ratio ($ADR = \frac{\text{Advances}}{\text{Advances} + \text{Declines}}$).
  - Classify Market Regime deterministically based on breadth, average directional strength, and sector alignment.
  - Output structured `MarketRegimeAssessment` with `strategy_compatibility` and `risk_conditions` that acts as a mandatory pre-condition gate for the Trade Advisor.

### C. Sector Flow Engine (Defect: Static & Disconnected from Stock Selection)
- **Current Defect:**
  - In `MarketXRayView.tsx`, sectors are displayed in a table with simple average change percentages.
  - Clicking a sector does nothing; user cannot see leading stocks, active order blocks, or affordable setups for their capital.
  - Sector relative strength against Nifty benchmark is not computed.
- **V2 Correction:**
  - Calculate Sector Relative Strength (RS), breadth participation (% advancing stocks in sector), and momentum trend.
  - Add interactive sector drill-down modal/view showing:
    1. Leading stocks in that sector.
    2. Confirmed Order Blocks.
    3. Affordable candidates for user's capital.
    4. Rejected candidates with plain-English reasons (e.g. "Price ₹2,460 exceeds capital ₹1,000", "Opposite excursion violated 2:1 asymmetry").
  - Feed sector flow into `SECTOR_MOMENTUM` strategy.

### D. Strategy Intelligence Engine & Historical Backtest Validation (Defect: Mock Backtesting & Missing Strategies)
- **Current Defect:**
  - `backend/app/api/v1/backtest.py` lines 21-40 returns hardcoded dummy JSON without running any backtest!
  - `PersonalTradeAdvisor` only knows about Bullish Order Blocks. No support for Opening Range Breakout (ORB), VWAP Pullback, Liquidity Sweep, Momentum Continuation, or Sector-Aligned Momentum.
  - No check whether a strategy is actually profitable after Groww brokerage, exchange charges, and slippage before recommending it live.
- **V2 Correction:**
  - Build a modular Strategy Registry with 6 distinct deterministic quantitative strategies:
    1. `OB_RETEST`: Confirmed Order Block Retest.
    2. `ORB`: Opening Range Breakout (15-min / 30-min).
    3. `VWAP_PULLBACK`: Institutional VWAP Retest.
    4. `LIQUIDITY_SWEEP`: Prior session high/low liquidity sweep with displacement.
    5. `MOMENTUM_CONTINUATION`: Strong directional expansion with volume support.
    6. `SECTOR_MOMENTUM`: Top stock in leading sector breaking out.
  - Build genuine historical backtest engine with completed candle bars, Groww fees, conservative fill modeling, and calculate real Net Expectancy, Win Rate, Profit Factor, and Max Drawdown.
  - Gate live recommendations: strategies with negative historical after-cost expectancy are marked `STRATEGY NOT VALIDATED` and disqualified.

### E. Personal Trade Advisor (Defect: Static Calculator vs Intelligent Assistant)
- **Current Defect:**
  - Advisor is hidden on tab 3; defaults to technical table and requires manual clicking.
  - Does not support risk in absolute Rupees (only percentages).
  - Lacks Beginner Mode: presents raw technical acronyms (Z level, R2, S1, ADR).
  - Does not provide a continuous decision status (`WAIT FOR ENTRY`, `ENTRY CONDITIONS MET`, `NO TRADE`, `MARKET CLOSED`).
- **V2 Correction:**
  - Make Personal Trade Advisor the primary default landing page (`Today`).
  - Implement dual modes:
    - **Beginner Mode (Default):** Simple inputs (Capital, Broker, Max Loss in ₹). Plain-English explanations. High-contrast status banner (`WAIT FOR ENTRY`, `ENTRY CONDITIONS MET`, `NO TRADE`, `MARKET CLOSED`). Plain-English rejection reasons.
    - **Advanced Mode:** Exposes OB zones, liquidity levels, VWAP, futures OI, full fee breakdown, and statistical expectancy.
  - Enforce market regime and sector alignment filters before approving any trade plan.

### F. Guided Beginner Trading Workflow & Live Monitor (Defect: Fragmented Lifecycle & No Step-by-Step Guidance)
- **Current Defect:**
  - Clicking "Start Trade" immediately creates a monitor record without guiding the beginner on how to place the order in their broker app or waiting for entry confirmation.
  - Live Monitor does not persist active trades if the browser refreshes or backend restarts.
  - Live Monitor alerts do not notify user of square-off countdown (15:15 IST deadline).
  - When an exit occurs, the trade is marked completed in memory, but never written to the Journal.
- **V2 Correction:**
  - Implement a 10-step guided workflow modal / panel:
    1. Opportunity explanation (why this stock was selected).
    2. Risk & Reward in Rupees (Max Profit ₹, Max Loss ₹ after fees).
    3. Live state monitoring (Waiting for price to enter entry zone).
    4. Entry Alert (Sound / banner notification when conditions met).
    5. Broker order placement instructions (Exact stock symbol, order type, quantity).
    6. Execution confirmation (User inputs actual filled price & quantity).
    7. Active position tracking (Live P&L, distance to target, distance to stop-loss).
    8. Exit Alert (Target hit, Stop-loss hit, or 15:15 IST square-off).
    9. Exit confirmation (User confirms broker exit price).
    10. Automatic ledger update (Journal entry saved, capital ledger updated).
  - Persist active trades to SQLite / JSON state file so trades survive restarts and navigation.

### G. Intelligent Trading Journal (Defect: Static Mock Data & No Performance Insights)
- **Current Defect:**
  - `journal.py` returns 3 static records hardcoded in Python.
  - Computes no actionable intelligence or analytics (e.g., fee drag %, regime performance, time-of-day edge).
- **V2 Correction:**
  - Real persistent journal store recording all completed live and paper trades.
  - Analytics engine computing:
    - Brokerage & tax drag (% of gross profit lost to fees).
    - Win rate and expectancy grouped by Market Regime.
    - Performance grouped by Strategy.
    - Performance grouped by Sector.
    - Plain-English diagnostic insights (e.g., *"Brokerage consumed 38% of gross gains due to small position sizes"*, *"Bullish trend regime produced 75% win rate versus 33% in choppy markets"*).

### H. Information Architecture & Navigation (Defect: Disjointed Layout)
- **Current Layout:**
  - 7 flat tabs with Trading Terminal first. Beginners are immediately greeted with complex canvas graphs and order block parameters.
- **V2 Redesign:**
  - **Mode Toggle:** `Beginner Mode` (default) vs `Advanced Mode`.
  - **Structured Navigation:**
    1. **Today** (`/today` or activeTab='today'): The Personal Trade Advisor with Guided Workflow (Landing page for beginners).
    2. **Market Intelligence** (`/market`): Integrated Market X-Ray, Sector Flow with stock drill-downs, and Market Breadth Regime.
    3. **Opportunities** (`/opportunities`): The advanced 3-column OrderBlock terminal with trajectories, analytical tiles, and spotlight picks.
    4. **Live Monitor** (`/monitor`): Active position tracker, square-off countdown, and alert center.
    5. **Journal** (`/journal`): Automated trade log with intelligent performance insights.
    6. **Strategy Lab** (`/strategy-lab`): Multi-strategy backtester, validation metrics, and paper trading sandbox.
    7. **Diagnostics** (`/diagnostics`): Upstox connection health, token activator, and data integrity metrics.

---

## 3. OrderFlow V2 Architecture & Data Dependency Flow

```mermaid
flowchart TD
    MD["1. Genuine Upstox V3 Market Data<br/>(218 NSE F&O Equities)"] --> SMS["2. Shared Market State & Snapshot Engine<br/>(LTP, OHLC, PrevClose, ADR, Vol, Fut OI)"]
    
    SMS --> MXR["3. Market X-Ray Engine<br/>- Breadth Ratio<br/>- Volatility Index<br/>- Market Regime Classification"]
    SMS --> SF["4. Sector Flow Engine<br/>- Sector Relative Strength<br/>- Sector Breadth<br/>- Interactive Stock Drill-down"]
    SMS --> OB["5. Order Block & Structure Engine<br/>- Confirmed 5m OBs<br/>- Monotonic Liquidity Levels"]
    
    MXR --> SE["6. Strategy Intelligence Engine<br/>- OB Retest, ORB, VWAP, Liquidity Sweep, Momentum<br/>- Regime Compatibility Gate"]
    SF --> SE
    OB --> SE
    
    SE --> HV["7. Historical Strategy Validation Engine<br/>- After-cost Expectancy<br/>- Groww Brokerage & Taxes<br/>- Out-of-sample Testing"]
    
    HV --> CR["8. Capital & Risk Solver<br/>- Whole-Share Optimization (Q >= 1)<br/>- Capital & Rupee Risk Constraints<br/>- Breakeven Tick Validation"]
    
    CR --> PTA["9. Personal Trade Advisor (Central Hub)<br/>- Beginner Mode / Advanced Mode<br/>- Decision: WAIT / ENTRY / NO TRADE / CLOSED<br/>- Plain-English Reasons & Rejections"]
    
    PTA --> GW["10. Guided Trading Workflow<br/>- 10-Step Interactive Onboarding<br/>- Broker Order Placement Guide<br/>- Execution Confirmation"]
    
    GW --> LM["11. Live Monitor Engine<br/>- Real-time P&L & Distance Meters<br/>- Square-off Countdown (15:15 IST)<br/>- Target/SL/Invalidation Alerts"]
    
    LM --> TJ["12. Intelligent Trading Journal<br/>- Auto-logged Executions<br/>- Fee Drag Analytics<br/>- Regime & Strategy Performance Insights"]
```

---

## 4. Implementation Task List (In Dependency Order)

### Task 1: Shared Market State & Market Regime Engine
- Extend `backend/app/services/quant/market_xray.py` to calculate:
  - Advance/Decline Participation Ratio.
  - Directional Strength Distribution (% stocks $> 1.0 \times \text{ADR}$).
  - Market Volatility measure.
  - Market Regime: `BULLISH_TREND`, `BEARISH_TREND`, `RANGE_BOUND`, `HIGH_VOLATILITY`, `UNCERTAIN`.
  - Structured `MarketRegimeAssessment` schema with strategy compatibility and plain-English beginner explanation.

### Task 2: Actionable Sector Flow with Interactive Stock Drill-Down
- Extend `backend/app/services/quant/market_xray.py` and API to provide:
  - Sector Relative Strength (RS), momentum trend, and sector rotation classification.
  - New endpoint `/api/v1/market/sector/{sector_name}/stocks` returning leading stocks, active order blocks, affordable candidates for user capital, and rejected candidates with plain-English reasons.

### Task 3: Multi-Strategy Engine & Historical Backtest Validation
- Create `backend/app/services/quant/strategies/`:
  - `registry.py`: Strategy definitions, rules, compatible regimes, and registration.
  - Implement 6 quantitative strategies: `OB_RETEST`, `ORB`, `VWAP_PULLBACK`, `LIQUIDITY_SWEEP`, `MOMENTUM_CONTINUATION`, `SECTOR_MOMENTUM`.
  - `engine.py`: Historical backtesting engine simulating trades across real bar data, Groww fees, conservative fills, and computing Net Expectancy, Win Rate, Profit Factor, Max Drawdown, and Sample Size.
  - Replace mock backtest API in `backend/app/api/v1/backtest.py` with the genuine strategy backtest engine.

### Task 4: Personal Trade Advisor V2 & Plain-English Engine
- Upgrade `backend/app/services/advisor/trade_generator.py`:
  - Gate plans by Market Regime compatibility and Sector alignment.
  - Accept risk in absolute Rupees (e.g. ₹50) or percentage.
  - Scan across all validated strategies in the registry.
  - Output decision banner: `WAIT_FOR_ENTRY`, `ENTRY_CONDITIONS_MET`, `NO_TRADE`, `DATA_UNAVAILABLE`, `MARKET_CLOSED`, `STRATEGY_NOT_VALIDATED`.
  - Generate beginner-friendly plain-English reasons and plain-English rejection summaries.

### Task 5: Guided 10-Step Trading Workflow & Persistent Live Monitor
- Upgrade `backend/app/services/trading/monitor.py` and `backend/app/api/v1/monitor.py`:
  - Persistent storage of monitored trades to disk/JSON so state survives reboots.
  - Auto-advance through guided workflow steps: Selection Explanation $\to$ Rupee Risk/Reward $\to$ Waiting for Entry $\to$ Entry Alert $\to$ Broker Entry Instructions $\to$ Manual Fill Confirmation $\to$ Active Live Tracking $\to$ Exit Alert $\to$ Manual Exit Confirmation $\to$ Auto-Journaling.
  - Square-off countdown alert at 15:15 IST.

### Task 6: Persistent Intelligent Journal & Performance Intelligence
- Upgrade `backend/app/api/v1/journal.py`:
  - Connect monitor exit callback directly to journal recording.
  - Store trades persistently in JSON/SQLite.
  - Compute performance intelligence: Fee drag % (e.g., "Brokerage ate 32% of profits"), win rate by market regime, win rate by strategy, plain-English actionable recommendations.

### Task 7: Frontend V2 Reorganization & Mode Switcher
- Upgrade `frontend/src/app/page.tsx` and `Header.tsx`:
  - Add **Beginner Mode / Advanced Mode** switcher toggle.
  - Update top navigation to:
    - **Today** (Personal Trade Advisor with 10-step guided workflow - default landing page)
    - **Market Intelligence** (Integrated Market X-Ray, Sector Flow with interactive modal, Market Breadth Regime)
    - **Opportunities** (Advanced 3-Column OrderBlock visualizer)
    - **Live Monitor** (Active position tracking and alert desk)
    - **Journal** (Trade log with performance intelligence)
    - **Strategy Lab** (Backtesting & Strategy Validation)
    - **Diagnostics** (Upstox feed health & credentials)
  - Redesign `AdvisorPanel.tsx` with dedicated Beginner Mode view and 10-step guided workflow wizard.
  - Redesign `MarketXRayView.tsx` with Market Regime badge and Sector Drill-Down inspection.
  - Redesign `LiveMonitorView.tsx` and `JournalView.tsx` with performance intelligence.

### Task 8: Verification & Acceptance Testing
- Run Pytest automated test suites covering all newly created strategy, regime, advisor, and journal engines.
- Run frontend build (`npm run build`) to ensure 0 lint/TS errors.
- Test all 10 user acceptance scenarios (₹1,000 beginner capital, market deterioration, sector rotation, unaffordable stock rejection, entry alert, exit alert, trade closure to journal, disconnect warning, unvalidated strategy rejection, restart persistence).
