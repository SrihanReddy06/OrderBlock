# OrderFlow Master Plan
## OrderBlock-Style Trading Terminal with Personal Intraday Capital-Aware Advisor

---

### 1. Executive Summary & Vision

**OrderFlow** is a professional-grade, personal-use quantitative financial analytics web application designed for active Indian equities and F&O intraday traders. It reproduces and extends the publicly documented institutional mechanics of OrderBlock (`order-block.com`), bringing institutional smart-money concepts (Order Blocks, Breaks of Structure, Fair Value Gaps, Liquidity Pools) and Market Breadth analytics into a deterministic, high-performance terminal.

Crucially, OrderFlow extends standard charting and signal boards with a **Capital-Aware Personal Intraday Advisor**. When an intraday retail trader enters small or constrained capital (e.g., ₹1,000, ₹5,000, or ₹25,000), typical trading systems fail by recommending stocks whose share prices exceed the user's capital, or where statutory charges and brokerage wipe out any expected profit. OrderFlow's Advisor evaluates the complete scanned NSE F&O underlying universe (180+ stocks), filters for structural validity, evaluates realistic slippage and broker-specific transaction charges (Groww model), computes whole-share position sizing under strict capital and risk caps, and computes **Net Risk-to-Reward Ratio ($Net\text{ }RR$)** after all costs. If no trade provides positive net mathematical expectancy with at least the user's hurdle rate ($Net\text{ }RR \ge 1.5$), it deterministically returns **NO TRADE** accompanied by explicit mathematical and structural reasons.

---

### 2. Core Pillars & Scope

```mermaid
graph TD
    A[Market Data Engine] --> B[Quantitative Intelligence Core]
    B --> C[OrderBlock Detection Engine]
    B --> D[Liquidity & Levels Engine]
    B --> E[Market X-Ray & Sector Flow]
    C & D & E --> F[Personal Intraday Trade Advisor]
    F --> G[Trading Terminal & Chart Popup]
    F --> H[Live Trade Monitor & Alerts]
    H --> I[Journal & Performance Analytics]
    C & D & F --> J[Event-Driven Backtest & Paper Trading]
```

1. **Market Data Infrastructure (Module 1):**
   - High-throughput asynchronous feed consuming Upstox WebSocket V3 and Historical Candle API V3.
   - Dynamic NSE F&O stock universe discovery mapped to underlying cash equities.
   - Resilient real-time bar aggregator (1-minute and 5-minute candles synced to exchange timestamps).
   - Replay engine and synthetic deterministic demo mode for off-market hours and offline development.
   - Strict data integrity: duplicate deduplication, bad tick rejection, stale feed detection, and market holiday calendars.

2. **OrderBlock Stock Strength & Classification (Module 2):**
   - Dominant intraday excursion normalized by 50-calendar-day historical daily average movement ($ADR_{50}$).
   - 2:1 Asymmetry filter: dominant excursion from session open must exceed twice the counter excursion.
   - Classification into **Bullish**, **Bearish**, and **Choppy**.
   - Side-specific ranking recalculated every 60 seconds.
   - Selection of 3 Bullish Picks and 3 Bearish Picks adhering to sector diversification and corporate event risk restrictions.

3. **Smart Money Structure & Order Block Detection (Module 3):**
   - Operates strictly on completed 5-minute candles (zero look-ahead bias).
   - Confirmed Swing Highs / Swing Lows (fractal window $N=2$ completed candles on each side).
   - First 15-Minute Opening Range High/Low (ORH/ORL).
   - Break of Structure (BoS) confirmed by candle body close beyond swing point.
   - Fair Value Gaps (FVG) and Imbalance quantification.
   - Bullish & Bearish Order Blocks identified as the originating down/up candle preceding a displacement and BoS.
   - Zone tracking: Untested, Retested, Invalidation, and historical retention.

4. **Liquidity Analysis & Level Mapping (Module 4):**
   - Liquidity pools: unswept swing extremes, equal highs/lows (EQH/EQL), opening prices, session high/low, opposing OBs.
   - Bullish setup levels: $Z$ (Zone entry), $S_1$ (Invalidation/Stop), $R_1, R_2, R_3, R_4$ (Liquidity targets).
   - Bearish setup levels: $Z$ (Zone entry), $R_1$ (Invalidation/Stop), $S_1, S_2, S_3, S_4$ (Liquidity targets).
   - Gross Risk-to-Reward calculation: $Gross\text{ }RR = \frac{|R_2 - Z|}{|Z - S_1|}$.

5. **Market X-Ray & Sector Flow (Module 5):**
   - Real-time market distribution of ~185 F&O stocks across percentage tiers.
   - Advance / Decline / Choppy breadth meters.
   - Sector participation heat tiles and sector relative strength ranking.
   - Top 40 contenders (Top 20 Bullish, Top 20 Bearish) and 6 selected picks.

6. **Trading Terminal UI (Module 6):**
   - Compact, high-density, professional financial terminal built with Next.js, Tailwind CSS, and shadcn/ui.
   - Interactive charting powered by TradingView Lightweight Charts with custom plugins for Order Block bounding boxes, $Z$ levels, and target lines.
   - Quick popup inspector: 10-second setup evaluation with sparklines, volume profile, VWAP, and structure checklist.
   - Dark and light theme modes adhering to Bloomberg/institutional UI standards.

7. **Personal Intraday Trade Advisor (Module 7 & 8):**
   - Capital constraint solver (e.g. ₹1,000 capital, 1% risk limit).
   - Accurate Groww brokerage and Indian statutory taxation engine (STT, GST, Exchange charges, Stamp Duty, SEBI turnover, IPFT).
   - Slippage and tick size (₹0.05) break-even modeling.
   - Deterministic candidate ranking based on after-cost expectancy and execution feasibility.
   - Mandatory **NO TRADE** state when conditions are adverse.

8. **Live Trade Lifecycle & Paper Trading (Modules 9 - 12):**
   - State machine: `SCANNING` $\to$ `WAITING_FOR_ENTRY` $\to$ `ENTRY_CONFIRMED` $\to$ `ACTIVE_TRADE` $\to$ `TARGET_REACHED` / `STOP_LOSS_REACHED` / `INVALIDATED` / `EXPIRED`.
   - Mandatory manual trade confirmation (no direct real-money execution, zero regulatory ambiguity).
   - Simulated paper trading accounts with balance tracking (₹500, ₹1,000, ₹5,000, ₹10,000).
   - Event-driven backtesting engine with realistic slippage and statutory costs.
   - Trade journal with equity curve, drawdown, profit factor, win rate, and fees analysis.

---

### 3. High-Level System Architecture

```
+-------------------------------------------------------------------------+
|                              Next.js Frontend                           |
|  - Trading Terminal      - Market X-Ray           - Sector Flow Heatmap |
|  - Bullish / Bearish Top 20 Boards                - Order Block Popup   |
|  - Personal Capital Advisor Panel                 - Live Trade Monitor  |
|  - Paper Trading & Journal                        - Backtest Studio     |
+------------------------------------+------------------------------------+
                                     | REST (FastAPI) & WebSockets
                                     v
+-------------------------------------------------------------------------+
|                           FastAPI Python Backend                        |
|  - Module 1: Market Data Pipeline (Upstox WS V3 / Historical / Replay)  |
|  - Module 2: Directional Strength Engine (ADR Normalization, Excursion) |
|  - Module 3: Order Block & Structure Detector (5m Candles, BoS, FVG)    |
|  - Module 4: Liquidity Pool & Multi-Target Engine (Z, S1-S4, R1-R4)     |
|  - Module 5: Market X-Ray & Sector Aggregator                           |
|  - Module 7: Capital-Aware Intraday Advisor (Whole-share optimization)  |
|  - Module 8: Brokerage & Regulatory Tax Engine (Groww / Indian Rules)   |
|  - Module 9: Trade Lifecycle State Machine & Alert Dispatcher           |
|  - Module 10: Performance Journal & Analytics Engine                    |
|  - Module 11/12: Event-Driven Backtest & Paper Trading Service          |
+------------------------------------+------------------------------------+
                                     |
               +---------------------+---------------------+
               |                                           |
               v                                           v
     +-------------------+                       +-------------------+
     | PostgreSQL / async|                       | Redis / Memory    |
     | - Instruments     |                       | - Live Quotes     |
     | - Historical Bars |                       | - 60s Rankings    |
     | - OB Snapshots    |                       | - WS PubSub       |
     | - Trades/Journal  |                       | - Fast State Store|
     +-------------------+                       +-------------------+
```

---

### 4. Implementation Phasing Roadmap

| Phase | Description | Deliverables | Verification Milestone |
| :--- | :--- | :--- | :--- |
| **Phase 1** | Foundation & Database | Schema, models, migrations, docker-compose, config | DB models and schemas pass tests |
| **Phase 2** | Market Data Pipeline | Upstox WS/REST, 1m/5m aggregator, replay, demo feed | Synthetic and historical replay generates exact bars |
| **Phase 3** | Quantitative Algorithms | Strength ranking, 5m Order Block detector, liquidity, Groww tax engine | Pytest suite validating detection & fee maths |
| **Phase 4** | Trading Terminal UI | Next.js dashboard, TV Lightweight Charts, popup modal | Terminal renders responsive boards and popups |
| **Phase 5** | Capital Advisor Engine | Capital solver, ₹1,000 test case, net RR ranking, NO TRADE handler | End-to-end advisor recommendation tests pass |
| **Phase 6** | Trade Monitor & Journal | State machine, alert system, manual journal logging, analytics | Lifecycle transitions verify correctly in tests |
| **Phase 7** | Backtesting & Paper Trading | Event-driven historical engine, paper account balances | Replay backtest reproduces expected metrics |
| **Phase 8** | Integration & Deployment | End-to-end verification, Docker Compose setup, user documentation | Full automated test suite passes |
