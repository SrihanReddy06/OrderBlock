# DATA PROVENANCE, EXCHANGE TIMING & MARKET STRUCTURE AUDIT

**Project:** OrderFlow V4  
**Date:** November 25, 2026  
**Module Audited:** Market Data Telemetry, Exchange Calendar, Universe Mapping, Breadth vs Directional Expansion, and Order Block Lifecycle.

---

## 1. Exchange Session & Clock Separation

A critical flaw in previous versions was the conflation of **API Connection Status** with **NSE Market Session Status**. If an API token or simulation feed was active at 23:20 IST, the terminal incorrectly displayed `LIVE FEED` or `OPEN`, misleading users into believing intraday recommendations were valid for immediate execution.

### 1.1 Authoritative Session Calendar Implementation
Created `backend/app/services/market_data/session_calendar.py`:
- **Timezone:** Asia/Kolkata (`UTC+5:30`) enforced authoritatively via `zoneinfo.ZoneInfo("Asia/Kolkata")`.
- **Pre-Open Window:** `09:00:00` to `09:14:59` IST (`MarketSessionStatus.PRE_OPEN`).
- **Active Market Hours:** `09:15:00` to `15:15:00` IST (`MarketSessionStatus.ACTIVE`).
- **MIS Square-Off Window:** `15:15:00` to `15:30:00` IST (`MarketSessionStatus.SQUARE_OFF_CUTOFF`).
  - *Rule:* At or after 15:15 IST, all new intraday entries are strictly disabled to prevent involuntary broker square-off penalties (₹50+GST penalty per position).
- **Post-Market / Closed:** `15:30:00` to `09:00:00` IST, weekends (Saturday/Sunday), and official exchange holidays (`MarketSessionStatus.CLOSED`).

### 1.2 Telemetry Synchronization
In `backend/app/services/market_data/telemetry.py`:
- `market_session_status`: Explicit enum (`ACTIVE`, `CLOSED`, `PRE_OPEN`, `SQUARE_OFF_CUTOFF`).
- `status_label`: When market is closed, `status_label` evaluates to `MARKET CLOSED` regardless of whether the underlying feed is live or simulated.
- `last_verified_exchange_time`: Shows the exact timestamp of the last verified tick received from the exchange.
- `is_recommendation_enabled`: Returns `True` **only** when `market_session_status == MarketSessionStatus.ACTIVE` and time is prior to the 14:45 intraday cutoff.

---

## 2. Universe Mapping & Sector Classification Audit

### 2.1 Complete Elimination of General Diversified Dump
In previous builds, **77 stocks** were dumped into `GENERAL_DIVERSIFIED` because sector mappings were incomplete.

In OrderFlow V4 (`backend/app/services/market_data/universe.py`):
- All **218 NSE F&O equities** are mapped to genuine industrial sectors:
  - `BANKING` (e.g. HDFCBANK, ICICIBANK, SBIN, KOTAKBANK, AXISBANK, BANKBARODA, PNB)
  - `IT` (e.g. TCS, INFY, HCLTECH, WIPRO, TECHM, LTIM, PERSISTENT, COFORGE)
  - `OIL_GAS` (e.g. RELIANCE, ONGC, BPCL, IOC, GAIL)
  - `AUTO` (e.g. TATAMOTORS, MARUTI, M&M, BAJAJ-AUTO, HEROMOTOCO, TVSMOTOR)
  - `PHARMA` (e.g. SUNPHARMA, DRREDDY, CIPLA, LUPIN, DIVISLAB)
  - `METALS` (e.g. TATASTEEL, JSWSTEEL, HINDALCO, JINDALSTEL, VEDL)
  - `FMCG` (e.g. ITC, HINDUNILVR, NESTLEIND, BRITANNIA, TATACONSUM)
  - `POWER` (e.g. NTPC, POWERGRID, TATAPOWER, ADANIPOWER)
  - `FINANCE` (e.g. BAJFINANCE, BAJAJFINSV, CHOLAFIN, SHRIRAMFIN, MUTHOOTFIN)
  - `REALTY` (e.g. DLF, GODREJPROP, LODHA, OBEROIRLTY)
  - `INFRA` (e.g. LT, ADANIENT, ADANIPORTS, ULTRACEMCO, GRASIM)
  - `CONSUMER` (e.g. TITAN, ASIANPAINT, TRENT, HAVEELLS)
  - `TELECOM` (e.g. BHARTIARTL, INDUSTOWER)
  - `CHEMICALS` (e.g. SRF, PIDILITIND, PIIND)
- `GENERAL_DIVERSIFIED` count: **0 stocks** (100% eliminated).

### 2.2 Micro-Capital Liquid Equities Universe
To support ₹100–₹300 micro-capital intraday trading, `get_affordable_cash_equities()` was added, providing high-liquidity, broker-eligible cash equities trading below ₹200:
- `SUZLON` (~₹54.20)
- `IDFCFIRSTB` (~₹64.50)
- `NHPC` (~₹82.10)
- `PNB` (~₹98.40)
- `TATASTEEL` (~₹138.50)
- `IOC` (~₹132.80)
- `NBCC` (~₹89.30)

---

## 3. Market Breadth vs Directional Expansion Disambiguation

Previous terminal views showed contradictory counts (e.g. 140 advancing stocks but 60 bullish stocks, confusing users).

### 3.1 Strict Separation of Concepts
In `backend/app/services/quant/ranking.py` and `market_xray.py`:

1. **Market Breadth (Price Change vs Previous Close):**
   - $\text{Advancing Count}$: Stocks where $\text{LTP} > \text{Previous Close}$.
   - $\text{Declining Count}$: Stocks where $\text{LTP} < \text{Previous Close}$.
   - $\text{Unchanged Count}$: Stocks where $\text{LTP} == \text{Previous Close}$.
   - **Reconciliation Constraint:**
     $$\text{Advancing} + \text{Declining} + \text{Unchanged} = \text{Universe Total}$$

2. **Intraday Directional Expansion (Price Movement from Open):**
   - Calculated via the OrderBlock Upward/Downward Asymmetry ratio:
     $$\text{Upward Asymmetry} = \frac{\text{High} - \text{Open}}{\max(0.001, \text{High} - \text{Low})}$$
     $$\text{Downward Asymmetry} = \frac{\text{Open} - \text{Low}}{\max(0.001, \text{High} - \text{Low})}$$
   - $\text{Bullish Count}$: Upward Asymmetry $\ge 2 \times$ Downward Asymmetry.
   - $\text{Bearish Count}$: Downward Asymmetry $\ge 2 \times$ Upward Asymmetry.
   - $\text{Choppy Count}$: Balanced intraday excursion (neither side dominates by $2:1$).

Both sets of counts are computed independently, exposed explicitly via `/api/v1/market/xray`, and rendered with distinct visual headers in the frontend.

---

## 4. Order Block Lifecycle & The POLICYBZR Invalidation Fix

### 4.1 The Defect
In audit scenario D, `POLICYBZR` traded at ₹1089.10 with an established Bullish Order Block whose stop-loss/invalidation level was ₹1111.14. Despite the live price penetrating 22 rupees below the invalidation level, the terminal marked the zone as `UNTESTED`, presenting an invalidated setup to the user.

### 4.2 Lifecycle State Machine
Added explicit lifecycle tracking to `OrderBlockZone` (`backend/app/services/quant/order_block.py`):
- `status`: `UNTESTED` $\to$ `TESTED` $\to$ `INVALIDATED`.
- Timestamps:
  - `formation_time`: Bar timestamp of initial impulse breakout.
  - `confirmation_time`: Timestamp of structural close confirming the block.
  - `first_retest_time`: Timestamp when price first touched the top boundary of the zone.
  - `invalidation_time`: Timestamp when price penetrated the invalidation level.

### 4.3 Live Price Evaluation
Implemented `OrderBlockZone.evaluate_live_price(current_price: float)`:
- For **Bullish Order Block**:
  $$\text{If } \text{Price}_{\text{live}} < \text{Invalidation Level} \implies \text{status} = \text{INVALIDATED}$$
- In `trade_generator.py`:
  Any candidate whose active order block has been invalidated by live price is immediately rejected with diagnostic reason: `ORDER_BLOCK_INVALIDATED_BY_LIVE_PRICE`.

---

## 5. Verification Checklist

- [x] Timezone verified as IST UTC+5:30 across backend and frontend.
- [x] Recommendation generation hard-locked outside 09:15–14:45 IST.
- [x] 218 F&O equities mapped to genuine industrial sectors (0 general diversified).
- [x] Advance/Decline strictly separated from Bullish/Bearish directional expansion.
- [x] Real-time invalidation of breached order blocks mathematically verified.
