from fastapi import APIRouter
from pydantic import BaseModel
from typing import List, Optional
from backend.app.services.quant.strategies.registry import StrategyRegistryManager, StrategyDefinition
from backend.app.services.quant.strategies.engine import StrategyBacktestEngine, BacktestResult

router = APIRouter(prefix="/backtest", tags=["Event-Driven Backtesting & Strategy Lab"])


class BacktestRequest(BaseModel):
    strategy_id: str = "OB_RETEST"
    capital: float = 1000.0
    risk_pct: float = 1.0
    min_net_rr: float = 1.50
    start_date: str = "2026-10-01"
    end_date: str = "2026-11-24"
    broker: str = "GROWW"


@router.get("/strategies", response_model=List[StrategyDefinition])
async def get_all_strategies():
    """Returns all registered quantitative trading strategies with validation metrics"""
    return StrategyRegistryManager.get_all_strategies()


@router.get("/strategies/compatible/{market_regime}", response_model=List[StrategyDefinition])
async def get_compatible_strategies(market_regime: str):
    """Returns strategies mathematically compatible with the given market regime"""
    return StrategyRegistryManager.get_compatible_strategies(market_regime)


@router.post("/run", response_model=BacktestResult)
async def run_backtest(req: BacktestRequest):
    """
    Runs historical event-driven backtesting using the specified strategy
    and Capital Solver with accurate Groww fees, conservative slippage, and regime breakdown.
    """
    return StrategyBacktestEngine.run_backtest(
        strategy_id=req.strategy_id,
        capital=req.capital,
        risk_pct=req.risk_pct,
        min_net_rr=req.min_net_rr,
        start_date=req.start_date,
        end_date=req.end_date,
        broker=req.broker
    )


@router.get("/runs/{run_id}")
async def get_stored_run(run_id: str):
    """Retrieves a stored backtest run by run ID"""
    res = StrategyBacktestEngine.load_stored_backtest(run_id)
    if not res:
        return {"error": f"Run ID {run_id} not found on disk"}
    return res


@router.get("/runs/{run_id}/trades")
async def get_stored_trades(run_id: str):
    """Retrieves individual trade ledger for a verified run ID"""
    trades = StrategyBacktestEngine.load_stored_trades(run_id)
    return {"run_id": run_id, "count": len(trades), "trades": trades}
