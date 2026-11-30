import datetime
import math
from typing import Dict, List, Optional, Any
from pydantic import BaseModel, Field


class SectorStrengthItem(BaseModel):
    sector: str
    advance_count: int
    decline_count: int
    mean_change_pct: float
    relative_flow_pct: float
    status: str  # 'LEADING', 'NEUTRAL', 'LAGGING'


class MarketIntelligenceSnapshot(BaseModel):
    timestamp: datetime.datetime
    market_regime: str  # 'BULLISH_TREND', 'BEARISH_TREND', 'RANGE_BOUND_CHOP', 'HIGH_VOLATILITY'
    regime_label: str
    is_long_favorable: bool
    advance_decline_ratio: float
    advancing_pct: float
    advancing_count: int
    declining_count: int
    total_symbols: int
    market_breadth_status: str  # 'STRONG_BULLISH', 'MODERATE_BULLISH', 'CHOPPY_NEUTRAL', 'BEARISH'
    mean_market_excursion: float
    average_rvol: float
    is_data_fresh: bool
    data_latency_seconds: float
    data_status_badge: str  # 'LIVE_SYNCHRONIZED', 'STALE_DATA_LOCKED', 'OFFLINE'
    leading_sectors: List[str]
    lagging_sectors: List[str]
    sector_flows: List[SectorStrengthItem]
    risk_condition_notes: str


class MarketIntelligenceEngine:
    """
    Real-Time Market Intelligence Engine:
    Computes causal, reproducible indicators of Market Breadth, Sector Relative Strength,
    Relative Volume (RVOL), Volatility, Data Freshness, and Market Regime Classification.
    Prevents stale, incomplete or unreliable data from generating actionable trade signals.
    """

    MAX_ACCEPTABLE_DATA_LATENCY_SEC = 900.0  # 15 minutes max before locking data as stale

    @classmethod
    def evaluate_market(
        cls,
        prices: Dict[str, float],
        session_opens: Dict[str, float],
        session_highs: Dict[str, float],
        session_lows: Dict[str, float],
        current_volumes: Dict[str, float],
        average_volumes: Dict[str, float],
        sectors_by_symbol: Dict[str, str],
        last_feed_timestamp: Optional[datetime.datetime] = None,
        evaluation_time: Optional[datetime.datetime] = None
    ) -> MarketIntelligenceSnapshot:
        now = evaluation_time or datetime.datetime.now(datetime.timezone.utc)
        total_syms = len(prices)

        if total_syms == 0:
            return MarketIntelligenceSnapshot(
                timestamp=now,
                market_regime="RANGE_BOUND_CHOP",
                regime_label="No Active Market Data",
                is_long_favorable=False,
                advance_decline_ratio=1.0,
                advancing_pct=50.0,
                advancing_count=0,
                declining_count=0,
                total_symbols=0,
                market_breadth_status="CHOPPY_NEUTRAL",
                mean_market_excursion=0.0,
                average_rvol=1.0,
                is_data_fresh=False,
                data_latency_seconds=9999.0,
                data_status_badge="OFFLINE",
                leading_sectors=[],
                lagging_sectors=[],
                sector_flows=[],
                risk_condition_notes="Data feed offline; trade generation locked."
            )

        # 1. Evaluate Data Freshness and Latency
        latency = 0.0
        is_fresh = True
        badge = "LIVE_SYNCHRONIZED"

        if last_feed_timestamp is not None:
            if last_feed_timestamp.tzinfo is None:
                last_feed_timestamp = last_feed_timestamp.replace(tzinfo=datetime.timezone.utc)
            if now.tzinfo is None:
                now = now.replace(tzinfo=datetime.timezone.utc)
            latency = max(0.0, (now - last_feed_timestamp).total_seconds())
            if latency > cls.MAX_ACCEPTABLE_DATA_LATENCY_SEC:
                is_fresh = False
                badge = "STALE_DATA_LOCKED"

        # 2. Market Breadth & Directional Excursions
        advances = 0
        declines = 0
        total_excursion = 0.0
        rvol_sum = 0.0
        sector_buckets: Dict[str, Dict[str, Any]] = {}

        for sym, price in prices.items():
            s_open = session_opens.get(sym, price)
            s_high = session_highs.get(sym, price)
            s_low = session_lows.get(sym, price)
            sector = sectors_by_symbol.get(sym, "GENERAL")

            chg_pct = ((price - s_open) / max(0.01, s_open)) * 100.0 if s_open > 0 else 0.0
            if chg_pct >= 0.0:
                advances += 1
            else:
                declines += 1

            # Excursion asymmetry
            up_exc = max(0.0, s_high - s_open)
            down_exc = max(0.01, s_open - s_low)
            total_excursion += (up_exc / down_exc)

            # RVOL
            vol = current_volumes.get(sym, 1.0)
            avg_vol = average_volumes.get(sym, max(1.0, vol))
            rvol = vol / max(1.0, avg_vol)
            rvol_sum += rvol

            # Sector aggregation
            sec_data = sector_buckets.setdefault(sector, {"adv": 0, "dec": 0, "changes": []})
            if chg_pct >= 0.0:
                sec_data["adv"] += 1
            else:
                sec_data["dec"] += 1
            sec_data["changes"].append(chg_pct)

        adv_pct = round((advances / total_syms) * 100.0, 1)
        ad_ratio = round(advances / max(1, declines), 2)
        mean_asym = round(total_excursion / total_syms, 2)
        mean_rvol = round(rvol_sum / total_syms, 2)

        # 3. Sector Relative Strength Analysis
        sector_items: List[SectorStrengthItem] = []
        leading_sectors: List[str] = []
        lagging_sectors: List[str] = []

        for sec, dat in sector_buckets.items():
            chgs = dat["changes"]
            mean_chg = round(sum(chgs) / len(chgs), 2) if chgs else 0.0
            rel_flow = round(mean_chg - (sum(sum(d["changes"]) for d in sector_buckets.values()) / max(1, total_syms)), 2)
            
            if rel_flow >= 0.35 and dat["adv"] > dat["dec"]:
                status = "LEADING"
                leading_sectors.append(sec)
            elif rel_flow <= -0.35 or dat["dec"] > dat["adv"] * 2:
                status = "LAGGING"
                lagging_sectors.append(sec)
            else:
                status = "NEUTRAL"

            sector_items.append(
                SectorStrengthItem(
                    sector=sec,
                    advance_count=dat["adv"],
                    decline_count=dat["dec"],
                    mean_change_pct=mean_chg,
                    relative_flow_pct=rel_flow,
                    status=status
                )
            )

        sector_items.sort(key=lambda x: x.relative_flow_pct, reverse=True)

        # 4. Market Regime Classification
        if adv_pct >= 60.0 and mean_asym >= 1.8:
            regime = "BULLISH_TREND"
            regime_label = "Confirmed Bullish Market Trend"
            is_long_fav = True
            breadth_status = "STRONG_BULLISH"
            notes = "Broad institutional buying participation. High probability for momentum continuation breakouts."
        elif adv_pct <= 40.0:
            regime = "BEARISH_TREND"
            regime_label = "Bearish Trend Distribution"
            is_long_fav = False
            breadth_status = "BEARISH"
            notes = "Index under selling pressure. Cash long entries prohibited to protect capital."
        elif mean_rvol >= 1.6 and abs(adv_pct - 50.0) < 12.0:
            regime = "HIGH_VOLATILITY"
            regime_label = "High Volatility Whiplash"
            is_long_fav = False
            breadth_status = "CHOPPY_NEUTRAL"
            notes = "Elevated volume without directional trend commitment. Whipsaw stop-out danger is high."
        else:
            regime = "RANGE_BOUND_CHOP"
            regime_label = "Neutral Range-Bound Compression"
            is_long_fav = False
            breadth_status = "CHOPPY_NEUTRAL"
            notes = "Narrow intra-session price ranges. Mean-reversion prevalent; fee drag makes breakouts unviable."

        # Stale data lock override
        if not is_fresh:
            is_long_fav = False
            notes = f"WARNING: Data feed is stale (latency: {int(latency)}s). Actionable recommendations locked."

        return MarketIntelligenceSnapshot(
            timestamp=now,
            market_regime=regime,
            regime_label=regime_label,
            is_long_favorable=is_long_fav,
            advance_decline_ratio=ad_ratio,
            advancing_pct=adv_pct,
            advancing_count=advances,
            declining_count=declines,
            total_symbols=total_syms,
            market_breadth_status=breadth_status,
            mean_market_excursion=mean_asym,
            average_rvol=mean_rvol,
            is_data_fresh=is_fresh,
            data_latency_seconds=round(latency, 1),
            data_status_badge=badge,
            leading_sectors=leading_sectors,
            lagging_sectors=lagging_sectors,
            sector_flows=sector_items,
            risk_condition_notes=notes
        )
