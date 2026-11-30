from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Optional
from backend.app.services.trading.monitor import trade_monitor, MonitoredTrade, TradeAlert

router = APIRouter(prefix="/monitor", tags=["Live Trade Monitoring"])


class StartTradeRequest(BaseModel):
    plan_id: str
    symbol: str
    entry_price: float
    target_price: float
    stop_loss_price: float
    quantity: int
    capital: float
    strategy_id: str = "OB_RETEST"
    market_regime: str = "BULLISH_TREND"
    sector: str = "GENERAL"
    environment: str = "LIVE"


class RecordEntryRequest(BaseModel):
    trade_id: str
    actual_price: float
    actual_quantity: Optional[int] = None


class RecordExitRequest(BaseModel):
    trade_id: str
    actual_price: float
    reason: str = "MANUAL_EXIT"


@router.get("/status")
async def get_monitor_status():
    """Returns active monitored trades and alerts history"""
    return {
        "active_trades": list(trade_monitor.active_trades.values()),
        "alerts": trade_monitor.alerts_history[-20:]
    }


@router.post("/start-trade")
async def start_trade(req: StartTradeRequest):
    trade = trade_monitor.start_monitoring_plan(
        plan_id=req.plan_id,
        symbol=req.symbol,
        entry_price=req.entry_price,
        target_price=req.target_price,
        stop_loss_price=req.stop_loss_price,
        quantity=req.quantity,
        capital=req.capital,
        strategy_id=req.strategy_id,
        market_regime=req.market_regime,
        sector=req.sector,
        environment=req.environment
    )
    return {"status": "success", "trade": trade}


@router.post("/record-entry")
async def record_entry(req: RecordEntryRequest):
    trade = trade_monitor.record_manual_entry(req.trade_id, req.actual_price, req.actual_quantity)
    if not trade:
        raise HTTPException(status_code=404, detail="Trade not found.")
    return {"status": "success", "trade": trade}


@router.post("/record-exit")
async def record_exit(req: RecordExitRequest):
    trade = trade_monitor.record_manual_exit(req.trade_id, req.actual_price, req.reason)
    if not trade:
        raise HTTPException(status_code=404, detail="Trade not found.")
    return {"status": "success", "trade": trade}
