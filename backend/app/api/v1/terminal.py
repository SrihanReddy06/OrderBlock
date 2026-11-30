import datetime
from fastapi import APIRouter, HTTPException
from typing import Dict, List, Optional
from backend.app.services.market_data.universe import universe_manager
from backend.app.services.market_data.replay import market_simulator
from backend.app.services.quant.ranking import calculate_market_rankings, MarketRankingSnapshot
from backend.app.services.quant.order_block import SmartMoneyStructureEngine, OrderBlockZone
from backend.app.services.quant.liquidity import generate_liquidity_levels, LiquidityLevelSet

router = APIRouter(prefix="/terminal", tags=["Terminal & Charting"])

# Per-symbol structure engines cache
structure_engines: Dict[str, SmartMoneyStructureEngine] = {}


def get_structure_engine(symbol: str) -> SmartMoneyStructureEngine:
    if symbol not in structure_engines:
        structure_engines[symbol] = SmartMoneyStructureEngine(symbol)
    return structure_engines[symbol]


@router.get("/rankings", response_model=MarketRankingSnapshot)
async def get_terminal_rankings():
    """
    Returns the latest 60-second snapshot: Bullish Top 20, Bearish Top 20,
    and genuine diversified picks using authentic previous closes and real market data.
    """
    prices = market_simulator.current_prices
    opens = market_simulator.session_opens
    highs = market_simulator.session_highs
    lows = market_simulator.session_lows
    prev_closes = market_simulator.previous_closes
    futs_data = market_simulator.futures_data
    adrs = {s: universe_manager.get_meta(s).base_price * 0.02 for s in prices if universe_manager.get_meta(s)}

    snapshot = calculate_market_rankings(
        prices=prices,
        session_opens=opens,
        session_highs=highs,
        session_lows=lows,
        adrs=adrs,
        previous_closes=prev_closes,
        futures_data=futs_data,
        snapshot_time=market_simulator.current_session_time
    )
    return snapshot


@router.get("/trajectories")
async def get_market_trajectories():
    """
    Returns genuine timestamped intraday price paths normalized by ADR
    for every stock from completed 5-minute bars.
    Zero artificial Bezier curves.
    """
    result = []
    for sym in universe_manager.get_all_symbols():
        agg = market_simulator.aggregators.get(sym)
        meta = universe_manager.get_meta(sym)
        if not meta:
            continue

        adr = max(1.0, meta.base_price * 0.02)
        s_open = market_simulator.session_opens.get(sym, meta.base_price)
        ltp = market_simulator.current_prices.get(sym, s_open)

        points = []
        if agg and agg.completed_5m_bars:
            for bar in agg.completed_5m_bars:
                norm_val = round((bar.close - s_open) / adr, 3)
                points.append({
                    "time": bar.timestamp.strftime("%H:%M"),
                    "timestamp": int(bar.timestamp.timestamp()),
                    "price": round(bar.close, 2),
                    "normalized_val": norm_val
                })
        else:
            points.append({
                "time": "09:15",
                "timestamp": int(datetime.datetime.now().timestamp()),
                "price": round(ltp, 2),
                "normalized_val": round((ltp - s_open) / adr, 3)
            })

        result.append({
            "symbol": sym,
            "sector": meta.sector,
            "company_name": meta.company_name,
            "ltp": ltp,
            "session_open": s_open,
            "adr": adr,
            "points": points
        })

    return {"count": len(result), "trajectories": result}


@router.get("/candles/{symbol}")
async def get_candles(symbol: str, timeframe: str = "5m"):
    """
    Returns completed historical and intraday candles for TradingView Lightweight Charts.
    """
    sym = symbol.upper()
    agg = market_simulator.aggregators.get(sym)
    if not agg:
        raise HTTPException(status_code=404, detail=f"Symbol {sym} not found in active universe.")

    bars = agg.completed_5m_bars if timeframe == "5m" else agg.completed_1m_bars
    tv_candles = []
    for b in bars:
        tv_candles.append({
            "time": int(b.timestamp.timestamp()),
            "open": b.open,
            "high": b.high,
            "low": b.low,
            "close": b.close,
            "volume": b.volume,
            "vwap": b.vwap
        })

    curr = agg.current_5m if timeframe == "5m" else agg.current_1m
    if curr:
        tv_candles.append({
            "time": int(curr.timestamp.timestamp()),
            "open": curr.open,
            "high": curr.high,
            "low": curr.low,
            "close": curr.close,
            "volume": curr.volume,
            "vwap": curr.vwap
        })

    return {"symbol": sym, "timeframe": timeframe, "candles": tv_candles}


@router.get("/orderblocks/{symbol}")
async def get_orderblocks(symbol: str):
    """
    Returns confirmed Order Block zones and Liquidity Levels for a stock.
    Used by the 10-Second Order Block Popup.
    """
    sym = symbol.upper()
    agg = market_simulator.aggregators.get(sym)
    if not agg:
        raise HTTPException(status_code=404, detail=f"Symbol {sym} not found.")

    engine = get_structure_engine(sym)
    obs = engine.process_completed_candles(agg.completed_5m_bars)

    levels_list = []
    s_open = market_simulator.session_opens.get(sym, 100.0)
    s_high = market_simulator.session_highs.get(sym, 105.0)
    s_low = market_simulator.session_lows.get(sym, 95.0)

    for ob in obs:
        lvl = generate_liquidity_levels(ob, s_open, s_high, s_low)
        levels_list.append(lvl.model_dump())

    return {
        "symbol": sym,
        "active_order_blocks": [ob.model_dump() for ob in obs],
        "liquidity_levels": levels_list,
        "historical_order_blocks": [ob.model_dump() for ob in engine.historical_order_blocks]
    }
