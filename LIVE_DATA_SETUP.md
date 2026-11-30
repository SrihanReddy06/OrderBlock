# ORDERFLOW — LIVE UPSTOX V3 MARKET DATA INTEGRATION & SETUP GUIDE

This guide details the procedure for connecting OrderFlow to live exchange feeds via the official **Upstox API V3** (WebSocket streaming & Historical Candle APIs) or running in development modes.

---

## 1. Operating Modes
OrderFlow supports three mutually exclusive operating modes configured via environment variables:

| Mode | Environment Variable | Description | Telemetry Badge |
| :--- | :--- | :--- | :--- |
| **Live Upstox Feed** | `MARKET_DATA_MODE=LIVE` | Connects directly to Upstox WebSocket V3 and streams real-time NSE F&O ticks. | `LIVE FEED` (Neon Green) |
| **Deterministic Demo** | `MARKET_DATA_MODE=SYNTHETIC_DEMO` | Built-in market simulator producing realistic excursions, pullbacks, and order block retests within circuit bounds. | `DEMO FEED` (Electric Cyan) |
| **Historical Replay** | `MARKET_DATA_MODE=REPLAY` | Replays completed historical session candles stored in SQLite / PostgreSQL. | `HISTORICAL REPLAY` (Sky Blue) |

---

## 2. Upstox API V3 Credentials Setup

### Step 1: Create an Upstox Developer App
1. Log in to the [Upstox Developer Console](https://developer.upstox.com/).
2. Create a new application:
   - **App Name:** `OrderFlow Terminal`
   - **Redirect URL:** `http://localhost:8000/api/v1/auth/upstox/callback`
3. Note your **API Key** (`UPSTOX_API_KEY`) and **API Secret** (`UPSTOX_API_SECRET`).

### Step 2: Configure Environment Variables
In `backend/.env` (or project root `.env`):
```env
# Operating Mode
MARKET_DATA_MODE=LIVE

# Upstox V3 Credentials
UPSTOX_API_KEY=your_upstox_api_key_here
UPSTOX_API_SECRET=your_upstox_api_secret_here
UPSTOX_REDIRECT_URI=http://localhost:8000/api/v1/auth/upstox/callback
UPSTOX_ACCESS_TOKEN=

# Feed Safety Settings
FEED_STALENESS_THRESHOLD_SECONDS=120
MARKET_OPEN_TIME_IST=09:15
MARKET_CLOSE_TIME_IST=15:30
```

---

## 3. Daily OAuth2 Authentication Flow
Under NSE exchange guidelines, Upstox access tokens expire daily at 03:30 AM IST and require user authorization once each morning:

1. **Start Backend Server:**
   ```bash
   .\backend\venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
   ```
2. **Initiate Login:**
   Open browser at:
   `http://127.0.0.1:8000/api/v1/auth/upstox/login`
   This redirects to Upstox's secure login page for OTP verification.
3. **Callback & Token Capture:**
   Upon successful login, Upstox redirects back with an authorization code. OrderFlow automatically exchanges this code for a bearer `access_token` and caches it in memory and persistent storage.

---

## 4. WebSocket V3 Connection & Instrument Subscription

The client in `backend/app/services/market_data/upstox_client.py` handles the connection lifecycle:

```python
# WebSocket endpoint (protobuf-encoded binary stream)
WS_URL = "wss://api.upstox.com/v3/feed/market-data-feed"

# Mode: 'full' for LTP, OHLC, Volume, Bid-Ask, and Futures Open Interest
payload = {
    "guid": "orderflow_sub_1",
    "method": "sub",
    "params": {
        "mode": "full",
        "instrumentKeys": [
            "NSE_EQ|INE002A01018",  # RELIANCE
            "NSE_EQ|INE040A01034",  # HDFCBANK
            "NSE_EQ|INE009A01021",  # INFY
            "NSE_EQ|INE467B01029",  # TCS
            # ... complete 86 mapped F&O underlying equities
        ]
    }
}
```

### Automatic Recovery & Resilience
- **Heartbeat & Keep-Alive:** Implements ping/pong every 30 seconds.
- **Exponential Backoff Reconnect:** Automatically reconnects with intervals of 1s, 2s, 4s, 8s up to 60s upon network interruption.
- **Duplicate Removal:** Tick deduplication based on sequence IDs and timestamps.
- **Bad Tick Filtering:** Discards ticks deviating $> 10\%$ from the last traded price in under 1 second.

---

## 5. Telemetry & Safety Gating
OrderFlow includes strict safety protections:
- If WebSocket messages stop arriving for $> 120$ seconds during market hours, the system transitions to `DATA STALE`.
- In `DATA STALE` or `DISCONNECTED` mode, the Personal Trade Advisor automatically disables live order generation (`is_recommendation_enabled = False`) to prevent executing on stale quotes.
