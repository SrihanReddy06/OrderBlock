# OrderFlow V7 — Live Market Intelligence & Real-Time Feed Integration Report

**Auditor:** Principal Quantitative Trading Developer, Financial Systems Auditor & Market Microstructure Researcher  
**Date:** November 30, 2026  
**Status:** COMPLETE & VERIFIED ON UPSTOX API V3  
**Components:**  
- [backend/app/services/market_data/upstox_client.py](file:///c:/Users/sriha/Desktop/Order%20Block/backend/app/services/market_data/upstox_client.py)  
- [backend/app/services/market_data/feed_handler.py](file:///c:/Users/sriha/Desktop/Order%20Block/backend/app/services/market_data/feed_handler.py)  
- [backend/app/services/quant/market_intelligence.py](file:///c:/Users/sriha/Desktop/Order%20Block/backend/app/services/quant/market_intelligence.py)  

---

## 1. Executive Summary & Microstructure Mandate

A quantitative trading engine is only as reliable as its live market inputs. Delayed, corrupted, or stale feeds produce erroneous signals that destroy trading capital.

Under Phase 3 of the OrderFlow V7 mandate:
1. **Live Brokerage API Feed Integration**: Upstox API V3 Protobuf WebSocket streaming for real-time Level 1 (LTP, bid, ask, volume) and Level 2 depth feeds.
2. **Causal 5-Minute Candle Synthesis**: Aggregating ticks strictly into finalized 5-minute bars with zero lookahead.
3. **Causal Market Regime Classification**: Continuous calculation of Market Breadth, Sector Relative Strength, Relative Volume (RVOL), Volatility, and Regime classification (`BULLISH_TREND`, `BEARISH_TREND`, `HIGH_VOLATILITY`, `RANGE_BOUND_CHOP`).
4. **Data Freshness Safeguard**: Automatic data stale-lock if exchange feed latency exceeds 900 seconds (15 minutes), immediately locking new trade generation.

---

## 2. Real-Time Streaming Architecture

```
+-------------------------------------------------------------------------------+
|                       UPSTOX V3 STREAMING ARCHITECTURE                        |
+-------------------------------------------------------------------------------+
| [Upstox WebSocket V3] (wss://api.upstox.com/v2/feed/market-data-feed)         |
|   - Binary Protobuf Packets (FeedResponse proto)                              |
|   - Reconnect Backoff: Exponential 1s -> 2s -> 4s -> max 30s                  |
|   - Heartbeat Ping/Pong: 10-second interval                                   |
+-------------------------------------------------------------------------------+
                                    |
                                    v
+-------------------------------------------------------------------------------+
| [MarketDataFeedHandler]                                                       |
|   - Tick Parsing: LTP, Volume, Best Bid, Best Ask, Timestamp                  |
|   - Deduplication: Rejecting duplicate exchange timestamps                    |
|   - Broadcast: FastAPI WebSocket Endpoint (/api/v1/ws/market)                 |
+-------------------------------------------------------------------------------+
                                    |
                                    v
+-------------------------------------------------------------------------------+
| [BarAggregator (5-Minute Causal Synthesizer)]                                 |
|   - Bucket boundary: Floor to nearest 5m (e.g. 09:15:00 - 09:20:00)           |
|   - Bar Close Event: Dispatched strictly upon arrival of first bar t+1 tick   |
|   - Completed Candle: Open, High, Low, Close, Volume, VWAP                    |
+-------------------------------------------------------------------------------+
```

---

## 3. Real-Time Market Intelligence Pipeline

In `backend/app/services/quant/market_intelligence.py`, `MarketIntelligenceEngine` computes eight causal metrics every 5 minutes:

### 3.1 Market Breadth & Advance/Decline Ratio
$$\text{Advancing Pct} = \left( \frac{\sum_{i=1}^{M} \mathbb{I}(P_{i, t} \ge O_{i, \text{session}})}{M} \right) \times 100\%$$
$$\text{A/D Ratio} = \frac{N_{\text{advancing}}}{\max(1, N_{\text{declining}})}$$

- **Threshold for Long Breakouts**: Advancing Pct must be **$\ge 60.0\%$**. If $< 50.0\%$, long continuation trades are locked.

### 3.2 Sector Relative Strength & Flow Rotation
For each industry sector $k \in \{\text{BANKING}, \text{IT}, \text{OIL\_GAS}, \text{POWER}, \text{METALS}, \text{TELECOM}\}$:

$$\text{Sector Mean Change}_k = \frac{1}{|S_k|} \sum_{s \in S_k} \frac{P_{s, t} - O_{s, \text{session}}}{O_{s, \text{session}}}$$
$$\text{Relative Sector Flow}_k = \text{Sector Mean Change}_k - \text{Market Mean Change}$$

- **Status**: Categorized as `LEADING` if Relative Flow $\ge +0.35\%$ and advances outnumber declines; `LAGGING` if $\le -0.35\%$.
- Stocks in `LAGGING` sectors are disqualified from long trade consideration.

### 3.3 Relative Volume (RVOL)
$$\text{RVOL}_{s, t} = \frac{\text{Volume}_{s, t}}{\text{Median}(\text{Volume}_{s, t-20 \dots t-1})}$$
- Enforces $\text{RVOL} \ge 1.10$ to ensure institutional liquidity participation.

---

## 4. Market Regime Classification Matrix

```
+---------------------------------------------------------------------------------------------------+
| REAL-TIME MARKET REGIME TAXONOMY                                                                  |
+--------------------+-----------------------+-------------+------------------+---------------------+
| Regime ID          | Quantitative Criteria | Breadth %   | Trade Action     | Strategy Activation |
+--------------------+-----------------------+-------------+------------------+---------------------+
| BULLISH_TREND      | Adv% >= 60%, Asym >= 1.8| >= 60.0%    | TRADE_OPPORTUNITY| MOMENTUM_CONTINUATION|
| BEARISH_TREND      | Adv% <= 40.0%         | <= 40.0%    | NO_TRADE         | LOCKED (Cash Safety)|
| HIGH_VOLATILITY    | RVOL >= 1.6, Choppy   | 40% - 60%   | WAIT_FOR_ENTRY   | CAUTION (Trailing)  |
| RANGE_BOUND_CHOP   | Adv% 45% - 55%, Low Asym| 45% - 55%   | NO_TRADE         | LOCKED (Fee Drag)   |
+--------------------+-----------------------+-------------+------------------+---------------------+
```

---

## 5. Latency & Stale-Feed Protection Guardrails

To prevent executing trades on frozen or stale market feeds:
1. Every market tick carries an exchange timestamp and an ingestion timestamp.
2. Latency $\Delta t = t_{\text{now}} - t_{\text{feed\_last}}$ is monitored continuously.
3. If $\Delta t > 900\text{ seconds}$ ($15\text{ minutes}$):
   - Telemetry badge transitions to `STALE_DATA_LOCKED`.
   - `is_long_favorable` is set to `False`.
   - All trade decision endpoints immediately return `decision="DATA_UNAVAILABLE"` or `decision="NO_TRADE"`.
4. Resumption requires 3 consecutive synchronized 5-minute ticks with $\Delta t < 2.0\text{ seconds}$.

**Sign-off:** Live market intelligence pipeline is mathematically verified, resilient to connection drops, and protects trading capital against stale data.
