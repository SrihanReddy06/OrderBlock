# OrderFlow System Architecture

---

### 1. High-Level Architecture Topology

```
+-----------------------------------------------------------------------------------------+
|                                    CLIENT LAYER                                         |
|                                                                                         |
|   Next.js 14+ (App Router) / TypeScript / Tailwind CSS / shadcn/ui                      |
|   +-----------------------+  +-----------------------+  +---------------------------+   |
|   |   Trading Terminal    |  |  Market X-Ray & Flow  |  |  Personal Trade Advisor   |   |
|   |  - Bullish Top 20     |  |  - Advance/Decline    |  |  - Capital constraint UI  |   |
|   |  - Bearish Top 20     |  |  - Sector Heatmap     |  |  - Net P&L & Fee breakdown|   |
|   |  - 6 Selected Picks   |  |  - Contenders Grid    |  |  - 1-Click Journal Sync   |   |
|   +-----------+-----------+  +-----------+-----------+  +-------------+-------------+   |
|               |                          |                            |                 |
|               +--------------------------+----------------------------+                 |
|                                          |                                              |
|                                          v                                              |
|                      TradingView Lightweight Charts (v4.x)                              |
|                      - Custom Order Block Zone Canvas Rendering                         |
|                      - Dynamic Multi-Target Lines (Z, S1-S4, R1-R4)                     |
|                      - Volume Profile & VWAP Overlays                                   |
+------------------------------------------+----------------------------------------------+
                                           | HTTPS / WSS
                                           v
+-----------------------------------------------------------------------------------------+
|                                   APPLICATION LAYER                                     |
|                                                                                         |
|   Python 3.11+ / FastAPI / Asyncio / Pydantic v2 / NumPy & Pandas                      |
|                                                                                         |
|   +---------------------------------------------------------------------------------+   |
|   | API Gateway & Routers (REST & WebSockets)                                       |   |
|   |  - /api/v1/market (universe, live quotes, sector breadth, X-Ray)                |   |
|   |  - /api/v1/terminal (top 20 boards, picks, OB details, chart candles)           |   |
|   |  - /api/v1/advisor (capital-aware plan generation, fee analysis)                |   |
|   |  - /api/v1/monitor & /api/v1/journal (state machine, trade logs, metrics)       |   |
|   |  - /api/v1/backtest & /api/v1/paper (historical replay, simulated orders)       |   |
|   |  - /ws/stream (live ticks, 60s rank updates, structure alerts)                  |   |
|   +---------------------------------------------------------------------------------+   |
|                                           |                                             |
|   +---------------------------------------v-----------------------------------------+   |
|   | Background Async Service Workers                                                |   |
|   |                                                                                 |   |
|   |  [Worker 1: Market Data Ingestion]                                              |   |
|   |  Upstox WebSocket V3 Client / Replay Engine -> Real-time Bar Aggregator (1m/5m)   |   |
|   |                                                                                 |   |
|   |  [Worker 2: Quantitative Strength Ranker]                                       |   |
|   |  Runs every 60s: Reads 50-day ADR baseline, computes dominant excursions,       |   |
|   |  applies 2:1 asymmetry filter, ranks Bull/Bear Top 20, picks 3 diversified picks |   |
|   |                                                                                 |   |
|   |  [Worker 3: Smart Money Structure & Order Block Detector]                      |   |
|   |  On 5m bar close: Swing fractal detection (N=2), BoS checks, FVG identification,|   |
|   |  OB zone generation, Retest tracking & Invalidation updates                     |   |
|   |                                                                                 |   |
|   |  [Worker 4: Personal Advisor & Sizing Engine]                                   |   |
|   |  Solves whole-share allocation: Capital, Groww Brokerage + Taxes, Net R:R,      |   |
|   |  Tick break-even, Statistical Expectancy, and deterministic NO TRADE checks     |   |
|   |                                                                                 |   |
|   |  [Worker 5: Trade Lifecycle State Monitor]                                      |   |
|   |  Tracks status: SCANNING -> WAITING_FOR_ENTRY -> ACTIVE -> TARGET/SL/EXPIRED    |   |
|   +---------------------------------------+-----------------------------------------+   |
+-------------------------------------------+---------------------------------------------+
                                            |
                    +-----------------------+-----------------------+
                    |                                               |
                    v                                               v
+---------------------------------------+       +---------------------------------------+
|             STORAGE LAYER             |       |            CACHE & PUBSUB             |
|                                       |       |                                       |
|  PostgreSQL 15+ (asyncpg / SQLAlchemy)|       |  Redis 7+ (redis-py / fakeredis)      |
|  - Instruments & Equity Mappings      |       |  - Real-time tick & L1 cache          |
|  - Historical Daily (50d ADR)         |       |  - 60-Second cached ranking snapshot  |
|  - 1-minute & 5-minute Bars           |       |  - Active Order Block zones cache     |
|  - Detected Order Blocks & Levels     |       |  - WebSocket Pub/Sub broadcast hub    |
|  - Trade Signals & Advisor Plans      |       |  - Session locks & token storage      |
|  - Paper Accounts & Journal Entries   |       +---------------------------------------+
|  - Backtest Runs & Metrics            |
+---------------------------------------+
```

---

### 2. Module Breakdown & File Organization

```
order-block/
├── backend/
│   ├── app/
│   │   ├── api/
│   │   │   ├── deps.py                  # Database and Redis dependency injection
│   │   │   └── v1/
│   │   │       ├── advisor.py           # Personal Intraday Advisor endpoints
│   │   │       ├── backtest.py          # Backtesting engine endpoints
│   │   │       ├── journal.py           # Trading journal & analytics endpoints
│   │   │       ├── market.py            # Universe, sectors, Market X-Ray
│   │   │       ├── monitor.py           # Live trade state machine endpoints
│   │   │       ├── paper.py             # Paper trading account endpoints
│   │   │       ├── terminal.py          # Top 20 boards, picks, OB details
│   │   │       └── websocket.py         # WebSocket streaming endpoint
│   │   ├── core/
│   │   │   ├── config.py                # Environment settings & validation (pydantic-settings)
│   │   │   ├── logging.py               # Structured JSON/console logger
│   │   │   └── security.py              # Credential management & token handling
│   │   ├── db/
│   │   │   ├── base.py                  # Declarative Base
│   │   │   ├── models.py                # SQLAlchemy async models
│   │   │   └── session.py               # Async engine and session maker
│   │   ├── services/
│   │   │   ├── advisor/
│   │   │   │   ├── capital_solver.py    # Whole-share capital & risk optimizer
│   │   │   │   ├── fee_engine.py        # Groww & statutory tax calculator
│   │   │   │   └── trade_generator.py   # Complete conditional trade plan builder
│   │   │   ├── market_data/
│   │   │   │   ├── aggregator.py        # 1-min & 5-min OHLCV candle aggregator
│   │   │   │   ├── feed_handler.py      # Upstox WS V3 & Replay router
│   │   │   │   ├── historical.py        # Upstox Historical API V3 client
│   │   │   │   ├── replay.py            # Deterministic tick/candle replay engine
│   │   │   │   └── universe.py          # F&O contract to cash equity mapper
│   │   │   ├── quant/
│   │   │   │   ├── excursion.py         # Dominant excursion & ADR normalization
│   │   │   │   ├── liquidity.py         # Z, R1-R4, S1-S4 liquidity generator
│   │   │   │   ├── market_xray.py       # Market breadth & sector flow aggregator
│   │   │   │   ├── order_block.py       # 5m swing fractal, BoS, FVG & OB detector
│   │   │   │   └── ranking.py           # 60s top 20 ranker & 3-pick selector
│   │   │   └── trading/
│   │   │       ├── backtester.py        # Event-driven backtest runner
│   │   │       ├── journal_service.py   # Metrics calculator (win rate, profit factor, DD)
│   │   │       ├── monitor.py           # Trade lifecycle state machine
│   │   │       └── paper_trader.py      # Simulated portfolio execution
│   │   └── main.py                      # FastAPI application entrypoint
│   ├── tests/
│   │   ├── test_advisor.py              # Unit tests for capital solver and fee engine
│   │   ├── test_fee_engine.py           # Groww fee engine against official examples
│   │   ├── test_market_data.py          # Candle aggregator and universe tests
│   │   ├── test_order_block.py          # OB detection and zero look-ahead tests
│   │   ├── test_quant_ranking.py        # Directional strength & 2:1 asymmetry tests
│   │   └── test_state_machine.py        # Trade lifecycle transition tests
│   ├── pyproject.toml / requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── app/
│   │   │   ├── layout.tsx               # Root layout with theme provider
│   │   │   ├── page.tsx                 # Main Trading Terminal view
│   │   │   ├── advisor/page.tsx         # Dedicated Personal Advisor page
│   │   │   ├── xray/page.tsx            # Market X-Ray & Sector Flow page
│   │   │   ├── journal/page.tsx         # Trading Journal & Analytics page
│   │   │   └── backtest/page.tsx        # Backtest & Paper Trading page
│   │   ├── components/
│   │   │   ├── advisor/                 # Advisor Input, Trade Plan, NO TRADE card
│   │   │   ├── chart/                   # Lightweight Chart with OB zones and levels
│   │   │   ├── popup/                   # 10-Second Order Block inspection popup
│   │   │   ├── terminal/                # Bullish & Bearish Top 20 tables, 6 picks
│   │   │   ├── ui/                      # shadcn/ui components (buttons, badges, dialogs)
│   │   │   └── xray/                    # Breadth tiles, sector flow heatbars
│   │   ├── hooks/
│   │   │   ├── useMarketData.ts         # WebSocket hooks for live prices and rankings
│   │   │   └── useTradeAdvisor.ts       # React Query hooks for advisor recommendations
│   │   ├── lib/
│   │   │   ├── api.ts                   # Axios / fetch client with typed responses
│   │   │   └── utils.ts                 # Formatting (INR currency, decimals, dates)
│   │   └── types/                       # Shared TypeScript interfaces
│   ├── package.json
│   ├── tailwind.config.ts
│   └── Dockerfile
├── docker-compose.yml
├── .env.example
└── README.md
```

---

### 3. Data Flow Pipelines

#### Pipeline A: Market Data & Candle Aggregation
1. **Tick Ingestion:** Upstox WebSocket V3 receives live market ticks (LTP, Volume, Bid, Ask, OI). In demo/offline mode, the `ReplayEngine` streams deterministic historical or synthetic ticks.
2. **Candle Aggregator:** Ticks are bucketed into 1-minute and 5-minute candles based on exchange timestamps.
3. **Bar Closure Trigger:** When a 5-minute bar completes at $XX:00, $XX:05, ..., $XX:55:
   - Bar is committed to PostgreSQL (`candles_5m`) and cached in Redis.
   - Dispatches event `NEW_5M_BAR` to the Order Block Detection Engine.

#### Pipeline B: 60-Second Directional Strength & Ranking
1. **Tick Interval:** Every 60 seconds (aligned to clock second 00), the Ranking Worker executes.
2. **Excursion Calculation:** Reads current session $Open, High, Low$ for all ~185 F&O stocks.
3. **Normalization:** Divides excursion by pre-cached $ADR_{50}$ (frozen at session open).
4. **Asymmetry Filter:** Enforces $(H-O) > 2(O-L)$ for Bullish, $(O-L) > 2(H-O)$ for Bearish.
5. **Ranking & Diversification:**
   - Sorts Top 20 Bullish and Top 20 Bearish contenders.
   - Selects Top 3 Bullish and Top 3 Bearish picks with sector restriction (no duplicates) and event risk exclusion.
6. **Publication:** Updates Redis cache key `market:rankings` and broadcasts snapshot over WebSocket `/ws/stream`.

#### Pipeline C: Smart Money Structure & Order Block Detection
1. **Swing Point Detection:** On completed bar $k$, inspects window $[k-4 \dots k]$. If bar $k-2$ is higher than its 2 preceding and 2 succeeding bars, confirms a Swing High at $k-2$.
2. **Break of Structure (BoS):** When a completed 5-minute candle closes ($Close > SwingHigh_{prior}$ for Bullish BoS), a structure break is triggered.
3. **Displacement & FVG Verification:** Checks if the displacement bar exceeded $1.5 \times ATR$ or left a Fair Value Gap.
4. **Order Block Registration:** Bounding box $[Low, High]$ of the originating down-candle is registered in the database as an active Bullish OB. $Z = High_{OB}$, $S_1 = Low_{OB}$.
5. **Retest & Invalidation Engine:** Real-time ticks track whether price enters $[S_1, Z]$ (Retest Trigger) or breaks below $S_1$ (Invalidation).

#### Pipeline D: Personal Intraday Trade Advisor Pipeline
1. **User Request:** User submits Capital (e.g. ₹1,000), Broker (Groww), Risk Limit (1%), Hurdle ($Net\text{ }RR \ge 1.5$).
2. **Candidate Scan:** Scans universe for confirmed Bullish Order Blocks with valid retest setups in the top-ranked contenders.
3. **Position Sizing:** Calculates maximum whole shares $Q = \min(\lfloor Capital / Entry \rfloor, \lfloor RiskLimit / RiskPerShare \rfloor)$.
4. **Groww Fee & Slippage Engine:** Computes exact STT, GST, SEBI, Exchange turnover, and Stamp Duty on entry, target, and stop-loss legs.
5. **Break-Even Price:** Rounds up to the nearest ₹0.05 tick size.
6. **Hurdle & Expectancy Check:** If $Net\text{ }Profit > 0$ and $Net\text{ }RR \ge 1.5$, candidate is added to the eligible pool.
7. **Ranking & Fallback:** Highest statistical expectancy plan returned as primary recommendation. If no candidate satisfies criteria, returns **NO TRADE** with structured diagnostics.

---

### 4. Concurrency, Reliability & Error Recovery

- **Stateless Application Layer:** FastAPI instances can scale horizontally; state is persisted in PostgreSQL and Redis.
- **Fail-Safe Fallbacks:**
  - If PostgreSQL is unavailable during local dev, SQLAlchemy switches seamlessly to an async SQLite database (`orderflow.db`).
  - If Redis is unavailable, an asynchronous in-memory cache/pubsub provider takes over seamlessly.
- **WebSocket Reconnection & Backoff:** Upstox WebSocket client implements exponential backoff ($1s, 2s, 4s, \dots, 60s$) with automatic token refresh validation and gap recovery from REST historical candles.
- **Stale Data Prevention:** If live market ticks stop arriving for $> 120$ seconds during market hours, the terminal displays a prominent warning badge: `DATA STALE - TRADING ADVISOR MUTED` to prevent execution on lagged quotes.
