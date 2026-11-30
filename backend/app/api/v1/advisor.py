from fastapi import APIRouter
from pydantic import BaseModel, Field
from typing import Optional, Dict, List, Any
import datetime

from backend.app.services.advisor.trade_generator import PersonalTradeAdvisor, ConditionalTradePlan
from backend.app.services.advisor.fee_engine import GrowwFeeEngine, GrowwFeeBreakdown
from backend.app.services.market_data.universe import universe_manager
from backend.app.services.market_data.replay import market_simulator
from backend.app.services.quant.ranking import calculate_market_rankings
from backend.app.services.quant.market_xray import compute_market_xray_and_sector_flow
from backend.app.services.quant.market_intelligence import MarketIntelligenceEngine, MarketIntelligenceSnapshot
from backend.app.services.quant.stock_scanner import IntelligentStockScanner, ScanResult
from backend.app.services.quant.adaptive_selector import AdaptiveStrategySelector, AdaptiveSelectionResult
from backend.app.services.quant.health_monitor import StrategyHealthMonitor, HealthMetrics
from backend.app.api.v1.terminal import get_structure_engine

router = APIRouter(prefix="/advisor", tags=["Personal Intraday Trade Advisor"])


class AdvisorRequest(BaseModel):
    capital: float = Field(default=100000.0, description="Available capital in INR")
    risk_pct: float = Field(default=1.0, description="Maximum risk per trade (%)")
    risk_rupees: Optional[float] = Field(default=None, description="Maximum risk per trade in absolute INR")
    min_net_rr: float = Field(default=1.50, description="Minimum net risk-to-reward ratio")
    broker: str = Field(default="GROWW", description="Brokerage platform")
    strategy: str = Field(default="MOMENTUM_CONTINUATION", description="Selected quantitative strategy")


class FeeCalcRequest(BaseModel):
    quantity: int
    buy_price: float
    sell_price: float


class ScannerRequest(BaseModel):
    capital: float = Field(default=100000.0, description="Available capital in INR")
    risk_pct: float = Field(default=1.0, description="Maximum risk per trade (%)")
    max_loss_rupees: Optional[float] = Field(default=None, description="Absolute risk cap")
    min_net_rr: float = Field(default=1.50, description="Minimum net R:R hurdle")
    broker: str = Field(default="GROWW", description="Broker name")


@router.post("/scan", response_model=ScanResult)
async def scan_market(req: ScannerRequest):
    """
    Automated Market Scanner ('Scan Market for Me'):
    Scans the eligible market universe for validated Momentum Continuation setups,
    evaluating causal asymmetry, consolidation flag integrity, volume, liquidity,
    and Groww statutory fee drag. Explains why each stock qualified or failed.
    """
    prices = market_simulator.current_prices
    opens = market_simulator.session_opens
    highs = market_simulator.session_highs
    lows = market_simulator.session_lows
    vols = {s: 100000.0 for s in prices}
    avg_vols = {s: 85000.0 for s in prices}
    sectors = {s: universe_manager.get_meta(s).sector for s in prices}

    market_intel = MarketIntelligenceEngine.evaluate_market(
        prices=prices,
        session_opens=opens,
        session_highs=highs,
        session_lows=lows,
        current_volumes=vols,
        average_volumes=avg_vols,
        sectors_by_symbol=sectors,
        last_feed_timestamp=market_simulator.current_session_time,
        evaluation_time=market_simulator.current_session_time
    )

    # Collect completed bars by symbol
    candles_by_sym = {}
    for sym in prices:
        agg = market_simulator.aggregators.get(sym)
        if agg and agg.completed_5m_bars:
            candles_by_sym[sym] = agg.completed_5m_bars

    symbols_meta = {
        s: {
            "company_name": universe_manager.get_meta(s).company_name,
            "sector": universe_manager.get_meta(s).sector
        }
        for s in prices
    }

    return IntelligentStockScanner.scan_universe(
        candles_by_symbol=candles_by_sym,
        market_intel=market_intel,
        user_capital=req.capital,
        risk_pct=req.risk_pct,
        max_loss_rupees=req.max_loss_rupees,
        min_net_rr=req.min_net_rr,
        broker_name=req.broker,
        symbols_meta=symbols_meta
    )


@router.post("/plan", response_model=ConditionalTradePlan)
async def generate_trade_plan(req: AdvisorRequest):
    """
    Universal Trading Decision Engine:
    Performs complete market analysis automatically and returns one of:
    - WAIT_FOR_ENTRY
    - TRADE_OPPORTUNITY
    - HOLD_POSITION
    - EXIT_POSITION
    - NO_TRADE
    - DATA_UNAVAILABLE
    - STRATEGY_SUSPENDED
    """
    # 1. Check Strategy Suspension Gate
    strat_check = AdaptiveStrategySelector.select_strategy(
        market_regime="BULLISH_TREND",
        user_capital=req.capital,
        preferred_strategy=req.strategy
    )

    if req.strategy.upper() not in ("MOMENTUM_CONTINUATION", "AUTO", ""):
        # User explicitly requested a suspended strategy
        sus_info = next((s for s in strat_check.suspended_strategies if s.strategy_id == req.strategy.upper()), None)
        if sus_info:
            now = market_simulator.current_session_time or datetime.datetime.now(datetime.timezone.utc)
            return ConditionalTradePlan(
                plan_id=f"PLAN_SUSPENDED_{now.strftime('%Y%m%d_%H%M%S')}",
                generated_at=now,
                symbol="STRATEGY SUSPENDED",
                company_name=sus_info.strategy_name,
                sector="N/A",
                is_no_trade=True,
                decision="STRATEGY_SUSPENDED",
                decision_label="Strategy Suspended to Protect Capital",
                plain_english_summary=f"The strategy '{sus_info.strategy_name}' is currently SUSPENDED from live paper trading. Reason: {sus_info.reason} To protect your capital, only 'MOMENTUM_CONTINUATION' is eligible.",
                rejection_reasons=[
                    f"STRATEGY_SUSPENDED: {sus_info.strategy_id} failed out-of-sample fee-adjusted validation.",
                    f"Historical Net Expectancy: ₹{sus_info.historical_net_expectancy:.2f}/trade.",
                    "Active capital allocation to this strategy is locked."
                ],
                user_capital=req.capital,
                broker_name=req.broker,
                strategy_id=sus_info.strategy_id,
                strategy_name=sus_info.strategy_name,
                validation_tier="RESEARCH_ONLY",
                statistical_evidence=f"Historical Profit Factor is {sus_info.profit_factor:.2f} (below 1.10 viability hurdle)."
            )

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
        preferred_strategy="MOMENTUM_CONTINUATION",
        ranking_snapshot=rankings,
        active_order_blocks=active_obs,
        market_xray=xray,
        current_time=market_simulator.current_session_time
    )

    return plan


@router.get("/strategies")
async def get_strategy_catalog():
    """Returns authoritative strategy catalog with lifecycle status and health"""
    sel = AdaptiveStrategySelector.select_strategy(market_regime="BULLISH_TREND", user_capital=100000.0)
    health = StrategyHealthMonitor.evaluate_strategy_health("MOMENTUM_CONTINUATION")
    return {
        "catalog": AdaptiveStrategySelector.STRATEGY_CATALOG,
        "eligible_for_paper_trading": [s.model_dump() for s in sel.eligible_strategies if s.is_eligible],
        "suspended_strategies": [s.model_dump() for s in sel.suspended_strategies],
        "health": health.model_dump()
    }


@router.get("/health", response_model=HealthMetrics)
async def get_strategy_health(strategy_id: str = "MOMENTUM_CONTINUATION"):
    """Returns rolling real-time health telemetry and circuit breaker status"""
    return StrategyHealthMonitor.evaluate_strategy_health(strategy_id)


@router.post("/calculate-fees", response_model=GrowwFeeBreakdown)
async def calculate_fees(req: FeeCalcRequest):
    """Calculates official Groww brokerage, STT, GST, Exchange charges, and tick break-even"""
    return GrowwFeeEngine.calculate_charges(
        quantity=req.quantity,
        buy_price=req.buy_price,
        sell_price=req.sell_price
    )
