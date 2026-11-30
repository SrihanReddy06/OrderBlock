from fastapi import APIRouter
from pydantic import BaseModel, Field
from typing import Optional
from backend.app.services.advisor.trade_generator import PersonalTradeAdvisor, ConditionalTradePlan
from backend.app.services.advisor.fee_engine import GrowwFeeEngine, GrowwFeeBreakdown
from backend.app.services.market_data.universe import universe_manager
from backend.app.services.market_data.replay import market_simulator
from backend.app.services.quant.ranking import calculate_market_rankings
from backend.app.services.quant.market_xray import compute_market_xray_and_sector_flow
from backend.app.api.v1.terminal import get_structure_engine

router = APIRouter(prefix="/advisor", tags=["Personal Intraday Trade Advisor"])


class AdvisorRequest(BaseModel):
    capital: float = Field(default=1000.0, description="Available capital in INR")
    risk_pct: float = Field(default=1.0, description="Maximum risk per trade (%)")
    risk_rupees: Optional[float] = Field(default=None, description="Maximum risk per trade in absolute INR")
    min_net_rr: float = Field(default=1.50, description="Minimum net risk-to-reward ratio")
    broker: str = Field(default="GROWW", description="Brokerage platform")
    strategy: str = Field(default="OB_RETEST", description="Selected quantitative strategy")


class FeeCalcRequest(BaseModel):
    quantity: int
    buy_price: float
    sell_price: float


@router.post("/plan", response_model=ConditionalTradePlan)
async def generate_trade_plan(req: AdvisorRequest):
    """
    Main Advisor endpoint: scans the eligible F&O universe under user capital constraints,
    runs Groww brokerage and Indian statutory fee math, position sizing, and returns
    a mathematically validated conditional trade plan or NO TRADE.
    """
    prices = market_simulator.current_prices
    opens = market_simulator.session_opens
    highs = market_simulator.session_highs
    lows = market_simulator.session_lows
    adrs = {s: universe_manager.get_meta(s).base_price * 0.02 for s in prices}

    rankings = calculate_market_rankings(
        prices=prices,
        session_opens=opens,
        session_highs=highs,
        session_lows=lows,
        adrs=adrs,
        snapshot_time=market_simulator.current_session_time
    )

    # Compute live Market X-Ray and Sector Flow
    xray = compute_market_xray_and_sector_flow(rankings)

    # Collect active order blocks across bullish contenders and affordable candidates
    active_obs = []
    scanned = set()
    candidate_symbols = [s.symbol for s in rankings.bullish_top_20]
    for s in rankings.all_ranked:
        if s.dominant_direction == "BULLISH" and s.ltp <= req.capital * 1.05 and s.symbol not in candidate_symbols:
            candidate_symbols.append(s.symbol)

    for sym in candidate_symbols:
        if sym in scanned:
            continue
        scanned.add(sym)
        agg = market_simulator.aggregators.get(sym)
        if agg:
            eng = get_structure_engine(sym)
            obs = eng.process_completed_candles(agg.completed_5m_bars)
            ltp = prices.get(sym, 0.0)
            if ltp > 0:
                obs = eng.evaluate_live_price(ltp)
            active_obs.extend(obs)

    plan = PersonalTradeAdvisor.generate_plan(
        available_capital=req.capital,
        risk_pct=req.risk_pct,
        risk_rupees=req.risk_rupees,
        min_net_rr=req.min_net_rr,
        broker_name=req.broker,
        preferred_strategy=req.strategy,
        ranking_snapshot=rankings,
        active_order_blocks=active_obs,
        market_xray=xray,
        current_time=market_simulator.current_session_time
    )

    return plan


@router.post("/calculate-fees", response_model=GrowwFeeBreakdown)
async def calculate_fees(req: FeeCalcRequest):
    """Calculates official Groww brokerage, STT, GST, Exchange charges, and tick break-even"""
    return GrowwFeeEngine.calculate_charges(
        quantity=req.quantity,
        buy_price=req.buy_price,
        sell_price=req.sell_price
    )
