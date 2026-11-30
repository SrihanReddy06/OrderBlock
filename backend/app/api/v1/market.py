from fastapi import APIRouter
from typing import Dict, List
from backend.app.services.market_data.universe import universe_manager
from backend.app.services.market_data.replay import market_simulator
from backend.app.services.market_data.telemetry import telemetry_manager, DataTelemetrySnapshot
from backend.app.services.market_data.feed_handler import feed_handler
from backend.app.services.market_data.live_sync import live_synchronizer
from backend.app.core.config import settings
from backend.app.services.quant.ranking import calculate_market_rankings
from backend.app.services.quant.market_xray import (
    compute_market_xray_and_sector_flow,
    MarketXRayData,
    drill_down_sector,
    SectorDrillDownResult,
    classify_market_regime,
    MarketRegimeAssessment
)

router = APIRouter(prefix="/market", tags=["Market Data & Universe"])


@router.get("/regime", response_model=MarketRegimeAssessment)
async def get_market_regime():
    """Returns real-time market regime assessment based on market breadth and volatility dispersion"""
    prices = market_simulator.current_prices
    opens = market_simulator.session_opens
    highs = market_simulator.session_highs
    lows = market_simulator.session_lows
    prev_closes = market_simulator.previous_closes
    adrs = {s: universe_manager.get_meta(s).base_price * 0.02 for s in prices}

    rankings = calculate_market_rankings(prices, opens, highs, lows, adrs, previous_closes=prev_closes)
    xray = compute_market_xray_and_sector_flow(rankings)
    return xray.regime


@router.get("/universe")
async def get_universe():
    """Returns complete mapped NSE F&O universe with metadata"""
    symbols = universe_manager.get_all_symbols()
    result = []
    for s in symbols:
        meta = universe_manager.get_meta(s)
        if meta:
            result.append(meta.model_dump())
    return {"status": "success", "count": len(result), "data": result}


@router.get("/xray", response_model=MarketXRayData)
async def get_market_xray():
    """Returns live market breadth, percentage buckets, and Sector Flow"""
    # Use current simulation / live cache quotes
    prices = market_simulator.current_prices
    opens = market_simulator.session_opens
    highs = market_simulator.session_highs
    lows = market_simulator.session_lows
    adrs = {s: universe_manager.get_meta(s).base_price * 0.02 for s in prices}

    rankings = calculate_market_rankings(prices, opens, highs, lows, adrs)
    xray = compute_market_xray_and_sector_flow(rankings)
    return xray


@router.get("/quotes")
async def get_quotes():
    """Returns current live quotes for all instruments"""
    quotes = {}
    for s, price in market_simulator.current_prices.items():
        s_open = market_simulator.session_opens.get(s, price)
        chg_pct = round(((price - s_open) / s_open) * 100.0, 2) if s_open > 0 else 0.0
        quotes[s] = {
            "symbol": s,
            "ltp": price,
            "open": s_open,
            "high": market_simulator.session_highs.get(s, price),
            "low": market_simulator.session_lows.get(s, price),
            "change_pct": chg_pct
        }
    return {"status": "success", "timestamp": market_simulator.current_session_time.isoformat(), "quotes": quotes}


@router.get("/telemetry", response_model=DataTelemetrySnapshot)
async def get_market_telemetry():
    """Returns data feed telemetry, staleness checks, and safety recommendation gates."""
    return telemetry_manager.get_snapshot(current_time=market_simulator.current_session_time)


@router.post("/set-mode")
async def set_market_feed_mode(data: Dict[str, str]):
    """
    Switches between 'LIVE', 'SYNTHETIC_DEMO', and 'REPLAY'.
    When set to 'LIVE', immediately connects to live exchange quotes.
    """
    new_mode = data.get("mode", "LIVE").upper()
    if new_mode == "LIVE":
        synced_count = await feed_handler.switch_to_live_mode()
        return {
            "status": "success",
            "mode": "LIVE",
            "message": f"Switched to LIVE FEED. Synced {synced_count} real exchange quotes.",
            "synced_instruments": synced_count
        }
    else:
        await feed_handler.switch_to_demo_mode()
        return {
            "status": "success",
            "mode": "SYNTHETIC_DEMO",
            "message": "Switched to SYNTHETIC_DEMO simulation feed."
        }


@router.post("/sync-live")
async def trigger_live_sync():
    """
    Instantly queries real exchange quotes for all 86 NSE F&O equities.
    """
    synced_count = await live_synchronizer.sync_universe_quotes()
    telemetry_manager.set_mode("LIVE")
    return {
        "status": "success",
        "synced_instruments": synced_count,
        "timestamp": live_synchronizer.last_sync_time.isoformat() if live_synchronizer.last_sync_time else None
    }


@router.post("/set-credentials")
async def set_upstox_credentials(data: Dict[str, str]):
    """
    Sets Upstox API credentials and access token, and triggers live connection.
    """
    token = data.get("access_token")
    api_key = data.get("api_key")
    api_secret = data.get("api_secret")

    if token:
        settings.UPSTOX_ACCESS_TOKEN = token
    if api_key:
        settings.UPSTOX_API_KEY = api_key
    if api_secret:
        settings.UPSTOX_API_SECRET = api_secret

    await feed_handler.switch_to_live_mode()
    return {"status": "success", "message": "Upstox credentials configured and LIVE feed activated."}


@router.get("/sector/{sector_name}/drill-down", response_model=SectorDrillDownResult)
async def get_sector_drill_down(sector_name: str, capital: float = 1000.0):
    """Returns interactive drill-down on a sector with affordable candidates and rejections"""
    prices = market_simulator.current_prices
    opens = market_simulator.session_opens
    highs = market_simulator.session_highs
    lows = market_simulator.session_lows
    prev_closes = market_simulator.previous_closes
    adrs = {s: universe_manager.get_meta(s).base_price * 0.02 for s in prices}

    rankings = calculate_market_rankings(prices, opens, highs, lows, adrs, previous_closes=prev_closes)
    return drill_down_sector(sector_name, rankings, user_capital=capital, active_obs=[])
