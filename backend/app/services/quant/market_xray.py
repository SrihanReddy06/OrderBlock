import datetime
from typing import Dict, List, Optional
from pydantic import BaseModel
from backend.app.services.quant.ranking import RankedStock, MarketRankingSnapshot
from backend.app.services.quant.order_block import OrderBlockZone
from backend.app.services.market_data.universe import universe_manager


class MarketRegimeAssessment(BaseModel):
    market_regime: str  # 'BULLISH_TREND', 'BEARISH_TREND', 'RANGE_BOUND', 'HIGH_VOLATILITY', 'UNCERTAIN'
    regime_label: str
    breadth_pct: float
    advance_decline_ratio: float
    advancing_count: int
    declining_count: int
    choppy_count: int
    average_market_change_pct: float
    volatility_score: float
    strategy_compatibility: List[str]
    supporting_evidence: List[str]
    risk_conditions: str
    is_long_favorable: bool
    data_freshness: str


class SectorFlowItem(BaseModel):
    sector: str
    stock_count: int
    advancing_count: int
    declining_count: int
    average_change_pct: float
    average_strength: float
    relative_strength: float  # Difference from whole-market average change
    dominant_flow: str  # 'LEADING', 'LAGGING', 'NEUTRAL'


class SectorDrillDownStock(BaseModel):
    symbol: str
    company_name: str
    ltp: float
    change_pct: float
    strength_score: float
    dominant_direction: str
    has_active_order_block: bool
    is_affordable: bool
    rejection_reason: Optional[str] = None


class SectorDrillDownResult(BaseModel):
    sector: str
    dominant_flow: str
    average_change_pct: float
    stock_count: int
    advancing_count: int
    declining_count: int
    leading_stocks: List[SectorDrillDownStock]
    affordable_candidates: List[SectorDrillDownStock]
    rejected_candidates: List[SectorDrillDownStock]
    active_order_blocks_count: int


class MarketXRayData(BaseModel):
    total_universe: int
    advancing_count: int      # Price > Previous Close
    declining_count: int      # Price < Previous Close
    unchanged_count: int      # Price == Previous Close
    bullish_count: int        # Dominant Excursion Asymmetry >= 2:1 UP
    bearish_count: int        # Dominant Excursion Asymmetry >= 2:1 DOWN
    choppy_count: int         # Failing 2:1 Asymmetry
    missing_stale_count: int = 0
    regime: MarketRegimeAssessment
    # Distribution buckets: >+3%, +1% to +3%, 0% to +1%, 0% to -1%, -1% to -3%, <-3%
    bucket_gt_3: int
    bucket_1_to_3: int
    bucket_0_to_1: int
    bucket_0_to_minus_1: int
    bucket_minus_1_to_minus_3: int
    bucket_lt_minus_3: int
    sector_flows: List[SectorFlowItem]


def classify_market_regime(
    advancing: int,
    declining: int,
    choppy: int,
    total: int,
    avg_change: float,
    leading_sectors_count: int,
    lagging_sectors_count: int,
    total_sectors: int
) -> MarketRegimeAssessment:
    """
    Deterministic Market Regime Classification based on breadth participation,
    net change, and cross-sector alignment.
    """
    safe_total = max(1, total)
    breadth_pct = round((advancing / safe_total) * 100.0, 1)
    declining_pct = round((declining / safe_total) * 100.0, 1)
    choppy_pct = round((choppy / safe_total) * 100.0, 1)
    ad_ratio = round(advancing / max(1, declining), 2)

    # Volatility heuristic based on extreme dispersion and choppy participation
    volatility = round(min(10.0, abs(avg_change) * 2.0 + (choppy_pct / 10.0)), 2)

    now_iso = datetime.datetime.now(datetime.timezone.utc).isoformat()

    # Rule 1: High Volatility regime
    if choppy_pct >= 45.0 or (breadth_pct >= 40.0 and declining_pct >= 40.0 and volatility >= 6.0):
        return MarketRegimeAssessment(
            market_regime="HIGH_VOLATILITY",
            regime_label="High Volatility / Erratic Participation",
            breadth_pct=breadth_pct,
            advance_decline_ratio=ad_ratio,
            advancing_count=advancing,
            declining_count=declining,
            choppy_count=choppy,
            average_market_change_pct=avg_change,
            volatility_score=volatility,
            strategy_compatibility=["LIQUIDITY_SWEEP"],
            supporting_evidence=[
                f"{choppy_pct:.1f}% of universe exhibiting choppy, non-directional expansion.",
                f"Wide dispersion between advancing ({advancing}) and declining ({declining}) stocks.",
                "High risk of stop-loss hunt; standard trend breakout strategies show high historical failure."
            ],
            risk_conditions="High risk of whipsaw. Trend-following long trades should be avoided or traded with half position size.",
            is_long_favorable=False,
            data_freshness=now_iso
        )

    # Rule 2: Strong Bullish Trend
    if breadth_pct >= 58.0 and avg_change > 0.30 and leading_sectors_count >= (total_sectors * 0.4):
        return MarketRegimeAssessment(
            market_regime="BULLISH_TREND",
            regime_label="Broad Bullish Expansion",
            breadth_pct=breadth_pct,
            advance_decline_ratio=ad_ratio,
            advancing_count=advancing,
            declining_count=declining,
            choppy_count=choppy,
            average_market_change_pct=avg_change,
            volatility_score=volatility,
            strategy_compatibility=["OB_RETEST", "ORB", "VWAP_PULLBACK", "MOMENTUM_CONTINUATION", "SECTOR_MOMENTUM"],
            supporting_evidence=[
                f"Healthy breadth participation with {breadth_pct:.1f}% advancing stocks ({advancing} of {total}).",
                f"Advance/Decline ratio stands strong at {ad_ratio:.2f}:1.",
                f"{leading_sectors_count} of {total_sectors} sectors are actively leading market momentum.",
                f"Market-wide average change is positive at +{avg_change:.2f}%."
            ],
            risk_conditions="Favorable for long intraday setups. Momentum continuation and pullback entries possess positive statistical edge.",
            is_long_favorable=True,
            data_freshness=now_iso
        )

    # Rule 3: Strong Bearish Trend
    if declining_pct >= 58.0 and avg_change < -0.30 and lagging_sectors_count >= (total_sectors * 0.4):
        return MarketRegimeAssessment(
            market_regime="BEARISH_TREND",
            regime_label="Market Under Distribution",
            breadth_pct=breadth_pct,
            advance_decline_ratio=ad_ratio,
            advancing_count=advancing,
            declining_count=declining,
            choppy_count=choppy,
            average_market_change_pct=avg_change,
            volatility_score=volatility,
            strategy_compatibility=["NO_LONG_TRADES", "LIQUIDITY_SWEEP"],
            supporting_evidence=[
                f"Dominant selling pressure with {declining_pct:.1f}% declining stocks ({declining} of {total}).",
                f"Advance/Decline ratio suppressed at {ad_ratio:.2f}:1.",
                f"{lagging_sectors_count} sectors are experiencing institutional distribution.",
                f"Market-wide average change is negative at {avg_change:.2f}%."
            ],
            risk_conditions="Unfavorable for cash long trades. High failure rate for bullish breakouts. Long-only advisor should remain in NO TRADE mode.",
            is_long_favorable=False,
            data_freshness=now_iso
        )

    # Rule 4: Range-Bound Market
    if 38.0 <= breadth_pct <= 58.0 and -0.40 <= avg_change <= 0.40:
        return MarketRegimeAssessment(
            market_regime="RANGE_BOUND",
            regime_label="Range-Bound / Neutral Consolidation",
            breadth_pct=breadth_pct,
            advance_decline_ratio=ad_ratio,
            advancing_count=advancing,
            declining_count=declining,
            choppy_count=choppy,
            average_market_change_pct=avg_change,
            volatility_score=volatility,
            strategy_compatibility=["OB_RETEST", "VWAP_PULLBACK"],
            supporting_evidence=[
                f"Balanced participation: {advancing} advancing vs {declining} declining stocks.",
                f"Index and universe consolidating within narrow change band ({avg_change:+.2f}%).",
                "Mean-reverting order block bounces in leading sectors show positive expectancy; avoid chasing breakouts."
            ],
            risk_conditions="Moderate risk. Trade only top-ranked stocks with confirmed order block support and tight invalidation levels.",
            is_long_favorable=True,
            data_freshness=now_iso
        )

    # Default Rule 5: Uncertain / Divergent
    return MarketRegimeAssessment(
        market_regime="UNCERTAIN",
        regime_label="Mixed / Sector Divergence",
        breadth_pct=breadth_pct,
        advance_decline_ratio=ad_ratio,
        advancing_count=advancing,
        declining_count=declining,
        choppy_count=choppy,
        average_market_change_pct=avg_change,
        volatility_score=volatility,
        strategy_compatibility=["SECTOR_MOMENTUM", "OB_RETEST"],
        supporting_evidence=[
            "Sector divergence: selective performance across isolated industry groups.",
            f"Breadth is mixed at {breadth_pct:.1f}% advances.",
            "Selective stock picking required; only trade stocks in top leading sectors."
        ],
        risk_conditions="Selective risk. Only setups strictly aligned with leading sectors are permitted.",
        is_long_favorable=True,
        data_freshness=now_iso
    )


def compute_market_xray_and_sector_flow(ranking_snapshot: MarketRankingSnapshot) -> MarketXRayData:
    """
    Computes whole-universe market distribution, Sector Flow participation,
    and institutional Market Regime Classification.
    """
    stocks = ranking_snapshot.all_ranked
    total = len(stocks)

    # Buckets
    b_gt_3 = sum(1 for s in stocks if s.change_pct >= 3.0)
    b_1_to_3 = sum(1 for s in stocks if 1.0 <= s.change_pct < 3.0)
    b_0_to_1 = sum(1 for s in stocks if 0.0 <= s.change_pct < 1.0)
    b_0_to_m1 = sum(1 for s in stocks if -1.0 < s.change_pct < 0.0)
    b_m1_to_m3 = sum(1 for s in stocks if -3.0 < s.change_pct <= -1.0)
    b_lt_m3 = sum(1 for s in stocks if s.change_pct <= -3.0)

    # Market-wide average change
    avg_mkt_change = round(sum(s.change_pct for s in stocks) / max(1, total), 2)

    # Group by sector
    sectors = universe_manager.get_all_sectors()
    sector_items: List[SectorFlowItem] = []

    for sec in sectors:
        sec_stocks = [s for s in stocks if s.sector == sec]
        if not sec_stocks:
            continue

        sec_count = len(sec_stocks)
        adv = sum(1 for s in sec_stocks if s.change_pct > 0)
        dec = sum(1 for s in sec_stocks if s.change_pct < 0)
        avg_chg = round(sum(s.change_pct for s in sec_stocks) / sec_count, 2)
        avg_str = round(sum(s.strength_score for s in sec_stocks) / sec_count, 4)
        rel_str = round(avg_chg - avg_mkt_change, 2)

        if rel_str >= 0.40 or avg_chg >= 0.75:
            flow = "LEADING"
        elif rel_str <= -0.40 or avg_chg <= -0.75:
            flow = "LAGGING"
        else:
            flow = "NEUTRAL"

        sector_items.append(
            SectorFlowItem(
                sector=sec,
                stock_count=sec_count,
                advancing_count=adv,
                declining_count=dec,
                average_change_pct=avg_chg,
                average_strength=avg_str,
                relative_strength=rel_str,
                dominant_flow=flow
            )
        )

    # Sort sectors by average change descending
    sector_items.sort(key=lambda x: x.average_change_pct, reverse=True)

    leading_count = sum(1 for s in sector_items if s.dominant_flow == "LEADING")
    lagging_count = sum(1 for s in sector_items if s.dominant_flow == "LAGGING")

    # Classify market regime using authentic advance/decline participation
    regime = classify_market_regime(
        advancing=ranking_snapshot.advancing_count,
        declining=ranking_snapshot.declining_count,
        choppy=ranking_snapshot.choppy_count,
        total=total,
        avg_change=avg_mkt_change,
        leading_sectors_count=leading_count,
        lagging_sectors_count=lagging_count,
        total_sectors=len(sector_items)
    )

    return MarketXRayData(
        total_universe=total,
        advancing_count=ranking_snapshot.advancing_count,
        declining_count=ranking_snapshot.declining_count,
        unchanged_count=ranking_snapshot.unchanged_count,
        bullish_count=ranking_snapshot.bullish_count,
        bearish_count=ranking_snapshot.bearish_count,
        choppy_count=ranking_snapshot.choppy_count,
        missing_stale_count=0,
        regime=regime,
        bucket_gt_3=b_gt_3,
        bucket_1_to_3=b_1_to_3,
        bucket_0_to_1=b_0_to_1,
        bucket_0_to_minus_1=b_0_to_m1,
        bucket_minus_1_to_minus_3=b_m1_to_m3,
        bucket_lt_minus_3=b_lt_m3,
        sector_flows=sector_items
    )


def drill_down_sector(
    sector_name: str,
    ranking_snapshot: MarketRankingSnapshot,
    user_capital: float = 1000.0,
    active_obs: Optional[List[OrderBlockZone]] = None
) -> SectorDrillDownResult:
    """
    Performs interactive drill-down on a specific sector:
    evaluates leading stocks, active order blocks, affordability against user capital,
    and plain-English rejection reasons.
    """
    sec_clean = sector_name.upper()
    sec_stocks = [s for s in ranking_snapshot.all_ranked if s.sector == sec_clean]
    sec_stocks.sort(key=lambda s: s.strength_score, reverse=True)

    ob_symbols = set()
    if active_obs:
        for ob in active_obs:
            if ob.status in ("UNTESTED", "RETESTED"):
                ob_symbols.add(ob.symbol)

    drill_stocks: List[SectorDrillDownStock] = []
    affordable: List[SectorDrillDownStock] = []
    rejected: List[SectorDrillDownStock] = []

    for s in sec_stocks:
        has_ob = s.symbol in ob_symbols
        is_aff = s.ltp <= user_capital
        rej_reason = None

        if not is_aff:
            rej_reason = f"Share price ₹{s.ltp:.2f} exceeds user capital of ₹{user_capital:.2f}."
        elif s.dominant_direction == "BEARISH":
            rej_reason = f"Stock is in confirmed bearish expansion (-{abs(s.change_pct):.2f}%)."
        elif s.dominant_direction == "CHOPPY":
            rej_reason = "Asymmetry ratio failed 2:1 dominance hurdle (choppy movement)."
        elif not has_ob:
            rej_reason = "No confirmed Order Block zone detected on 5m chart yet."

        item = SectorDrillDownStock(
            symbol=s.symbol,
            company_name=s.company_name,
            ltp=s.ltp,
            change_pct=s.change_pct,
            strength_score=s.strength_score,
            dominant_direction=s.dominant_direction,
            has_active_order_block=has_ob,
            is_affordable=is_aff,
            rejection_reason=rej_reason
        )
        drill_stocks.append(item)
        if is_aff and s.dominant_direction == "BULLISH" and has_ob:
            affordable.append(item)
        elif rej_reason:
            rejected.append(item)

    avg_chg = round(sum(s.change_pct for s in sec_stocks) / max(1, len(sec_stocks)), 2)
    adv = sum(1 for s in sec_stocks if s.change_pct > 0)
    dec = sum(1 for s in sec_stocks if s.change_pct < 0)

    flow = "NEUTRAL"
    if avg_chg >= 0.5:
        flow = "LEADING"
    elif avg_chg <= -0.5:
        flow = "LAGGING"

    return SectorDrillDownResult(
        sector=sec_clean,
        dominant_flow=flow,
        average_change_pct=avg_chg,
        stock_count=len(sec_stocks),
        advancing_count=adv,
        declining_count=dec,
        leading_stocks=drill_stocks[:10],
        affordable_candidates=affordable,
        rejected_candidates=rejected[:15],
        active_order_blocks_count=len([s for s in drill_stocks if s.has_active_order_block])
    )
