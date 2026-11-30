# OrderFlow Database Schema Specification

---

### 1. Database Architecture & Technology

- **Primary Database:** PostgreSQL 15+ (accessed asynchronously via `SQLAlchemy 2.0` and `asyncpg`).
- **Testing & Zero-Dependency Fallback:** SQLite with WAL mode (`aiosqlite`).
- **Cache & Fast Pub/Sub:** Redis 7+ (`redis-py` async) with fallback to Python `asyncio` memory cache.

---

### 2. Entity Relationship Diagram

```mermaid
erDiagram
    INSTRUMENTS ||--o{ HISTORICAL_DAILY : has
    INSTRUMENTS ||--o{ CANDLES_1M : aggregates
    INSTRUMENTS ||--o{ CANDLES_5M : aggregates
    INSTRUMENTS ||--o{ MARKET_RANKINGS : ranked_in
    INSTRUMENTS ||--o{ ORDER_BLOCKS : detects
    ORDER_BLOCKS ||--|| LIQUIDITY_LEVELS : maps
    ORDER_BLOCKS ||--o{ ADVISOR_PLANS : generates
    ADVISOR_PLANS ||--o{ TRADES : triggers
    PAPER_ACCOUNTS ||--o{ TRADES : records
    TRADES ||--o{ JOURNAL_NOTES : annotates
```

---

### 3. Detailed Table Definitions (SQL DDL)

#### 3.1 `instruments`
Stores the mapped NSE F&O universe and underlying equity symbols.
```sql
CREATE TABLE instruments (
    id SERIAL PRIMARY KEY,
    symbol VARCHAR(32) UNIQUE NOT NULL,       -- e.g. "RELIANCE", "TCS"
    trading_symbol VARCHAR(64) NOT NULL,      -- e.g. "NSE_EQ|INE002A01018"
    company_name VARCHAR(128) NOT NULL,
    sector VARCHAR(64) NOT NULL,              -- e.g. "ENERGY", "IT", "BANKING"
    lot_size INT NOT NULL DEFAULT 1,
    tick_size NUMERIC(6, 2) NOT NULL DEFAULT 0.05,
    is_fno_eligible BOOLEAN NOT NULL DEFAULT TRUE,
    has_event_today BOOLEAN NOT NULL DEFAULT FALSE, -- Earnings / board meeting
    adr_50 NUMERIC(10, 2) DEFAULT 0.00,       -- Frozen 50-calendar-day ADR
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_instruments_sector ON instruments(sector);
```

#### 3.2 `historical_daily`
Stores completed daily candles for historical baseline calculations.
```sql
CREATE TABLE historical_daily (
    id BIGSERIAL PRIMARY KEY,
    symbol VARCHAR(32) NOT NULL REFERENCES instruments(symbol) ON DELETE CASCADE,
    date DATE NOT NULL,
    open NUMERIC(10, 2) NOT NULL,
    high NUMERIC(10, 2) NOT NULL,
    low NUMERIC(10, 2) NOT NULL,
    close NUMERIC(10, 2) NOT NULL,
    volume BIGINT NOT NULL,
    daily_range NUMERIC(10, 2) GENERATED ALWAYS AS (high - low) STORED,
    CONSTRAINT uq_historical_daily UNIQUE (symbol, date)
);
CREATE INDEX idx_historical_symbol_date ON historical_daily(symbol, date DESC);
```

#### 3.3 `candles_5m`
Stores completed 5-minute candles used for market structure and order block detection.
```sql
CREATE TABLE candles_5m (
    id BIGSERIAL PRIMARY KEY,
    symbol VARCHAR(32) NOT NULL REFERENCES instruments(symbol) ON DELETE CASCADE,
    timestamp TIMESTAMP WITH TIME ZONE NOT NULL,
    open NUMERIC(10, 2) NOT NULL,
    high NUMERIC(10, 2) NOT NULL,
    low NUMERIC(10, 2) NOT NULL,
    close NUMERIC(10, 2) NOT NULL,
    volume BIGINT NOT NULL,
    vwap NUMERIC(10, 2),
    is_closed BOOLEAN NOT NULL DEFAULT TRUE,
    CONSTRAINT uq_candles_5m UNIQUE (symbol, timestamp)
);
CREATE INDEX idx_candles_5m_symbol_time ON candles_5m(symbol, timestamp DESC);
```

#### 3.4 `market_rankings`
Snapshot of directional strength, whole-universe percentiles, and classification every 60 seconds.
```sql
CREATE TABLE market_rankings (
    id BIGSERIAL PRIMARY KEY,
    snapshot_time TIMESTAMP WITH TIME ZONE NOT NULL,
    symbol VARCHAR(32) NOT NULL REFERENCES instruments(symbol) ON DELETE CASCADE,
    ltp NUMERIC(10, 2) NOT NULL,
    change_pct NUMERIC(6, 2) NOT NULL,
    session_open NUMERIC(10, 2) NOT NULL,
    session_high NUMERIC(10, 2) NOT NULL,
    session_low NUMERIC(10, 2) NOT NULL,
    excursion_up NUMERIC(10, 2) NOT NULL,
    excursion_down NUMERIC(10, 2) NOT NULL,
    dominant_direction VARCHAR(16) NOT NULL,  -- 'BULLISH', 'BEARISH', 'CHOPPY'
    asymmetry_ratio NUMERIC(6, 2) NOT NULL,
    strength_score NUMERIC(8, 4) NOT NULL,
    rank_in_direction INT,                    -- 1 to 20 or null
    percentile_rank NUMERIC(5, 2) NOT NULL,
    is_top_contender BOOLEAN NOT NULL DEFAULT FALSE,
    is_selected_pick BOOLEAN NOT NULL DEFAULT FALSE
);
CREATE INDEX idx_rankings_time_dir ON market_rankings(snapshot_time DESC, dominant_direction);
```

#### 3.5 `order_blocks`
Persisted smart money order block zones detected on completed 5-minute bars.
```sql
CREATE TABLE order_blocks (
    id VARCHAR(64) PRIMARY KEY,              -- e.g. "OB_RELIANCE_20261124_0945"
    symbol VARCHAR(32) NOT NULL REFERENCES instruments(symbol) ON DELETE CASCADE,
    timeframe VARCHAR(8) NOT NULL DEFAULT '5m',
    ob_type VARCHAR(16) NOT NULL,             -- 'BULLISH', 'BEARISH'
    formation_bar_time TIMESTAMP WITH TIME ZONE NOT NULL,
    confirmation_bar_time TIMESTAMP WITH TIME ZONE NOT NULL,
    high_boundary NUMERIC(10, 2) NOT NULL,    -- Upper edge
    low_boundary NUMERIC(10, 2) NOT NULL,     -- Lower edge
    zone_entry_z NUMERIC(10, 2) NOT NULL,     -- Z level
    invalidation_level NUMERIC(10, 2) NOT NULL, -- S1 for Bull, R1 for Bear
    has_fvg BOOLEAN NOT NULL DEFAULT FALSE,
    displacement_atr_mult NUMERIC(6, 2),
    status VARCHAR(16) NOT NULL DEFAULT 'UNTESTED', -- 'UNTESTED', 'RETESTED', 'INVALIDATED', 'EXPIRED'
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX idx_ob_symbol_status ON order_blocks(symbol, status);
```

#### 3.6 `liquidity_levels`
Mapped multi-targets generated alongside active order blocks.
```sql
CREATE TABLE liquidity_levels (
    id SERIAL PRIMARY KEY,
    order_block_id VARCHAR(64) NOT NULL REFERENCES order_blocks(id) ON DELETE CASCADE,
    symbol VARCHAR(32) NOT NULL,
    setup_direction VARCHAR(16) NOT NULL,
    level_z NUMERIC(10, 2) NOT NULL,
    level_s1 NUMERIC(10, 2) NOT NULL,
    level_s2 NUMERIC(10, 2) NOT NULL,
    level_s3 NUMERIC(10, 2) NOT NULL,
    level_s4 NUMERIC(10, 2) NOT NULL,
    level_r1 NUMERIC(10, 2) NOT NULL,
    level_r2 NUMERIC(10, 2) NOT NULL,
    level_r3 NUMERIC(10, 2) NOT NULL,
    level_r4 NUMERIC(10, 2) NOT NULL,
    gross_risk_reward NUMERIC(6, 2) NOT NULL
);
```

#### 3.7 `advisor_plans`
Stores capital-aware intraday recommendations generated by the Advisor engine.
```sql
CREATE TABLE advisor_plans (
    id VARCHAR(64) PRIMARY KEY,
    generated_at TIMESTAMP WITH TIME ZONE NOT NULL,
    user_capital NUMERIC(12, 2) NOT NULL,     -- e.g. 1000.00
    risk_pct NUMERIC(4, 2) NOT NULL,          -- e.g. 1.00%
    broker_name VARCHAR(32) NOT NULL DEFAULT 'GROWW',
    symbol VARCHAR(32) NOT NULL,
    direction VARCHAR(16) NOT NULL,
    is_no_trade BOOLEAN NOT NULL DEFAULT FALSE,
    rejection_reason TEXT,
    entry_price NUMERIC(10, 2),
    target_price NUMERIC(10, 2),
    stop_loss NUMERIC(10, 2),
    break_even_price NUMERIC(10, 2),
    quantity INT,                             -- Whole shares
    capital_required NUMERIC(12, 2),
    gross_potential_profit NUMERIC(10, 2),
    total_charges_target NUMERIC(10, 2),      -- STT + Brokerage + GST + etc
    total_charges_sl NUMERIC(10, 2),
    estimated_slippage NUMERIC(10, 2),
    net_potential_profit NUMERIC(10, 2),
    estimated_sl_cost NUMERIC(10, 2),
    net_risk_reward NUMERIC(6, 2),
    confirmation_conditions TEXT[],
    reasons TEXT[]
);
```

#### 3.8 `trades` & `paper_accounts`
Execution ledger for simulated paper trades and live monitored trades.
```sql
CREATE TABLE paper_accounts (
    id VARCHAR(32) PRIMARY KEY,               -- e.g. "SIM_1000"
    account_name VARCHAR(64) NOT NULL,
    initial_balance NUMERIC(12, 2) NOT NULL,  -- e.g. 1000.00
    available_balance NUMERIC(12, 2) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE trades (
    id VARCHAR(64) PRIMARY KEY,
    plan_id VARCHAR(64) REFERENCES advisor_plans(id),
    account_id VARCHAR(32) REFERENCES paper_accounts(id),
    symbol VARCHAR(32) NOT NULL,
    trade_type VARCHAR(16) NOT NULL,          -- 'PAPER', 'JOURNAL_MANUAL'
    direction VARCHAR(16) NOT NULL,           -- 'LONG', 'SHORT'
    status VARCHAR(32) NOT NULL,              -- 'WAITING_FOR_ENTRY', 'ACTIVE', 'TARGET_REACHED', 'SL_REACHED', etc.
    quantity INT NOT NULL,
    planned_entry NUMERIC(10, 2) NOT NULL,
    actual_entry NUMERIC(10, 2),
    planned_target NUMERIC(10, 2) NOT NULL,
    planned_stop_loss NUMERIC(10, 2) NOT NULL,
    actual_exit NUMERIC(10, 2),
    entry_time TIMESTAMP WITH TIME ZONE,
    exit_time TIMESTAMP WITH TIME ZONE,
    gross_pnl NUMERIC(10, 2) DEFAULT 0.00,
    brokerage_and_taxes NUMERIC(10, 2) DEFAULT 0.00,
    net_pnl NUMERIC(10, 2) DEFAULT 0.00,
    exit_reason VARCHAR(64),
    notes TEXT
);
CREATE INDEX idx_trades_status ON trades(status);
```
