from enum import Enum
from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class StrategyLifecycleStatus(str, Enum):
    UNTESTED = "UNTESTED"
    RESEARCH_IN_PROGRESS = "RESEARCH_IN_PROGRESS"
    INSUFFICIENT_DATA = "INSUFFICIENT_DATA"
    PRELIMINARY_RESULTS = "PRELIMINARY_RESULTS"
    OUT_OF_SAMPLE_FAILED = "OUT_OF_SAMPLE_FAILED"
    PAPER_TESTING = "PAPER_TESTING"
    APPROVED = "APPROVED"
    SUSPENDED = "SUSPENDED"
    RETIRED = "RETIRED"


class StrategyValidationSummary(BaseModel):
    run_id: Optional[str] = None
    strategy_id: str
    strategy_version: str = "1.0.0"
    lifecycle_status: StrategyLifecycleStatus = StrategyLifecycleStatus.UNTESTED
    dataset_source: str = "National Stock Exchange (NSE) Historical 5m Archive"
    dataset_hash: Optional[str] = None
    date_range: str = "Pending Backtest"
    sessions_count: int = 0
    sample_size_trades: int = 0
    winning_trades: int = 0
    losing_trades: int = 0
    win_rate_pct: float = 0.0
    confidence_interval: str = "N/A"
    average_net_win: float = 0.0
    average_net_loss: float = 0.0
    net_expectancy_per_trade: float = 0.0
    profit_factor: float = 0.0
    gross_profit: float = 0.0
    gross_loss: float = 0.0
    brokerage: float = 0.0
    taxes: float = 0.0
    slippage: float = 0.0
    total_charges_paid: float = 0.0
    total_net_pnl: float = 0.0
    max_drawdown_pct: float = 0.0
    consecutive_losses_max: int = 0
    no_trade_sessions: int = 0
    capital_utilization_pct: float = 0.0
    out_of_sample_profit_factor: Optional[float] = None
    out_of_sample_expectancy: Optional[float] = None
    out_of_sample_win_rate: Optional[float] = None
    cost_sensitivity_1_5x: Optional[float] = None
    supported_capitals: List[float] = Field(default_factory=list)
    supported_brokers: List[str] = Field(default_factory=list)
    is_live_eligible: bool = False
    rejection_reasons: List[str] = Field(default_factory=list)
    untested_reason: Optional[str] = "Pending reproducible walk-forward historical backtest."


class StrategyDefinition(BaseModel):
    strategy_id: str
    name: str
    version: str
    tagline: str
    description: str
    lifecycle_status: StrategyLifecycleStatus = StrategyLifecycleStatus.UNTESTED
    compatible_regimes: List[str]
    required_data: List[str]
    entry_conditions: List[str]
    confirmation_rules: List[str]
    invalidation_rules: List[str]
    target_selection_rule: str
    stop_loss_rule: str
    max_holding_bars: int
    is_validated: bool = False
    validation: StrategyValidationSummary


# Authoritative Strategy Registry with Complete Deterministic Specifications
STRATEGY_REGISTRY: Dict[str, StrategyDefinition] = {
    "OB_RETEST": StrategyDefinition(
        strategy_id="OB_RETEST",
        name="Confirmed Order Block Retest",
        version="2.1.0",
        tagline="Institutional Demand Zone Pullback",
        description="Identifies completed 5-minute displacement candles creating Fair Value Gaps. Waits for price to retest the order block entry zone (Z level) with declining volume before entering.",
        lifecycle_status=StrategyLifecycleStatus.UNTESTED,
        compatible_regimes=["BULLISH_TREND", "RANGE_BOUND"],
        required_data=["5m_candles", "order_block_zones", "volume_ma"],
        entry_conditions=[
            "Dominant Upward Asymmetry ratio >= 2.0x (expansion from open).",
            "Confirmed 5m Bullish Order Block formed with upper boundary (Z-level) and lower boundary (S1).",
            "Current bar low penetrates into the order block zone (Low <= Z and Close >= S1)."
        ],
        confirmation_rules=[
            "Retest candle must close in the upper 50% of its candle range (buying absorption tail).",
            "Retest volume is lower than the initial displacement bar volume (no aggressive selling)."
        ],
        invalidation_rules=[
            "Candle close below S1 boundary immediately invalidates the order block.",
            "Market X-Ray regime shifts to SEVERE_BEARISH."
        ],
        target_selection_rule="Next liquidity pool high or 1.5x risk distance (R1/R2).",
        stop_loss_rule="S1 boundary minus 1 instrument tick (₹0.05).",
        max_holding_bars=45,
        is_validated=False,
        validation=StrategyValidationSummary(
            strategy_id="OB_RETEST",
            strategy_version="2.1.0",
            lifecycle_status=StrategyLifecycleStatus.UNTESTED,
            untested_reason="Awaiting multi-month walk-forward backtest verification."
        )
    ),

    "ORB": StrategyDefinition(
        strategy_id="ORB",
        name="Opening Range Breakout (15-Minute)",
        version="1.8.0",
        tagline="Early Session Range Expansion",
        description="Tracks the High and Low established during the first 15 minutes of the session (09:15 to 09:30 IST). Triggers long when price breaks and closes above Opening Range High (ORH) with confirmed volume.",
        lifecycle_status=StrategyLifecycleStatus.UNTESTED,
        compatible_regimes=["BULLISH_TREND"],
        required_data=["5m_candles", "opening_range_levels"],
        entry_conditions=[
            "Market Regime is BULLISH_TREND with advance breadth >= 60%.",
            "Price breaks above the 15-minute Opening Range High (bars 1-3).",
            "Breakout candle volume exceeds 1.5x 20-period average volume."
        ],
        confirmation_rules=[
            "Bar close occurs strictly above the ORH level.",
            "Subsequent bar does not violate ORH by more than 0.1%."
        ],
        invalidation_rules=[
            "Price falls and closes below the Opening Range Midpoint.",
            "Time exceeds 13:00 IST without hitting target."
        ],
        target_selection_rule="ORH + 1.25x Opening Range Height.",
        stop_loss_rule="Opening Range Midpoint (50% retracement of opening 15m range).",
        max_holding_bars=36,
        is_validated=False,
        validation=StrategyValidationSummary(
            strategy_id="ORB",
            strategy_version="1.8.0",
            lifecycle_status=StrategyLifecycleStatus.UNTESTED,
            untested_reason="Awaiting multi-month walk-forward backtest verification."
        )
    ),

    "VWAP_PULLBACK": StrategyDefinition(
        strategy_id="VWAP_PULLBACK",
        name="Institutional VWAP Pullback",
        version="1.5.0",
        tagline="Volume-Weighted Value Retest",
        description="Filters equities trading significantly above the session VWAP. Initiates long entries when price pulls back to test the rising VWAP band with declining selling volume and forms a bullish rejection wick.",
        lifecycle_status=StrategyLifecycleStatus.UNTESTED,
        compatible_regimes=["BULLISH_TREND", "RANGE_BOUND"],
        required_data=["5m_candles", "vwap_bands"],
        entry_conditions=[
            "Stock price is above session VWAP and session VWAP slope is positive.",
            "Current 5m bar low touches within 0.15% of the VWAP line."
        ],
        confirmation_rules=[
            "Bullish rejection tail forming: lower wick >= 35% of total bar range.",
            "Bar closes above VWAP level."
        ],
        invalidation_rules=[
            "Full 5m candle close below VWAP - 0.20% (VWAP breakdown).",
            "Time past 14:15 IST."
        ],
        target_selection_rule="Session Day High + 0.5x ADR.",
        stop_loss_rule="Low of the VWAP rejection candle minus 2 ticks (₹0.10).",
        max_holding_bars=30,
        is_validated=False,
        validation=StrategyValidationSummary(
            strategy_id="VWAP_PULLBACK",
            strategy_version="1.5.0",
            lifecycle_status=StrategyLifecycleStatus.UNTESTED,
            untested_reason="Awaiting multi-month walk-forward backtest verification."
        )
    ),

    "SECTOR_MOMENTUM": StrategyDefinition(
        strategy_id="SECTOR_MOMENTUM",
        name="Leading Sector Rotation Follower",
        version="2.0.0",
        tagline="Institutional Sector Tailwinds",
        description="Identifies leading industry sectors experiencing net positive money flow. Selects the highest-ranked individual stock within that leading sector for directional breakout above session consolidation.",
        lifecycle_status=StrategyLifecycleStatus.UNTESTED,
        compatible_regimes=["BULLISH_TREND", "RANGE_BOUND"],
        required_data=["sector_flow_items", "market_rankings", "5m_candles"],
        entry_conditions=[
            "Sector Flow categorizes stock's sector as LEADING (relative flow >= +0.40%).",
            "Stock is within Top 3 ranked stocks in that sector.",
            "Price breaks above the 60-minute consolidation high."
        ],
        confirmation_rules=[
            "Bar volume is at least 1.3x higher than average volume during the consolidation.",
            "Sector index advances simultaneously (no inter-market divergence)."
        ],
        invalidation_rules=[
            "Sector relative flow drops below 0.0% (neutral/lagging).",
            "Price falls below the consolidation midpoint."
        ],
        target_selection_rule="Session High + 1.0x ADR extension.",
        stop_loss_rule="Low of the breakout bar or previous 15-minute swing low.",
        max_holding_bars=40,
        is_validated=False,
        validation=StrategyValidationSummary(
            strategy_id="SECTOR_MOMENTUM",
            strategy_version="2.0.0",
            lifecycle_status=StrategyLifecycleStatus.UNTESTED,
            untested_reason="Awaiting multi-month walk-forward backtest verification."
        )
    ),

    "LIQUIDITY_SWEEP": StrategyDefinition(
        strategy_id="LIQUIDITY_SWEEP",
        name="Liquidity Sweep & Reversal",
        version="1.2.0",
        tagline="Stop-Loss Hunt Absorption",
        description="Identifies sharp false breakdowns below previous session lows or opening range lows that are immediately reclaimed, trapping retail breakout sellers and triggering institutional short covering.",
        lifecycle_status=StrategyLifecycleStatus.UNTESTED,
        compatible_regimes=["HIGH_VOLATILITY", "RANGE_BOUND"],
        required_data=["prior_session_levels", "5m_candles", "volume"],
        entry_conditions=[
            "Price penetrates below Previous Day Low (PDL) by up to 0.4%, creating a swing low.",
            "Within 1-2 bars, a candle decisively reclaims PDL and closes back above it.",
            "Volume spike >= 1.5x 20-period average on the reclaim candle."
        ],
        confirmation_rules=[
            "Reclaim candle close is above PDL and in the upper 40% of its candle range.",
            "Next candle confirms by trading above the reclaim candle high."
        ],
        invalidation_rules=[
            "Price trades below the low of the sweep candle wick (actual structural low breached)."
        ],
        target_selection_rule="Session VWAP or Previous Session Midpoint (mean reversion).",
        stop_loss_rule="Low of the sweep wick minus 2 ticks (₹0.10).",
        max_holding_bars=25,
        is_validated=False,
        validation=StrategyValidationSummary(
            strategy_id="LIQUIDITY_SWEEP",
            strategy_version="1.2.0",
            lifecycle_status=StrategyLifecycleStatus.UNTESTED,
            untested_reason="Awaiting multi-month walk-forward backtest verification."
        )
    ),

    "MOMENTUM_CONTINUATION": StrategyDefinition(
        strategy_id="MOMENTUM_CONTINUATION",
        name="One-Sided Expansion Trend Continuation",
        version="1.9.0",
        tagline="Strong Intraday Trend Following",
        description="Captures relentless trending equities exhibiting >= 3.0x asymmetry ratio during broad market bullish expansions, entering upon breakout of a shallow 3 to 6-bar consolidation flag.",
        lifecycle_status=StrategyLifecycleStatus.UNTESTED,
        compatible_regimes=["BULLISH_TREND"],
        required_data=["asymmetry_ratio", "market_breadth", "5m_candles"],
        entry_conditions=[
            "Stock exhibits >= 3.0x upward asymmetry ratio (High - Open >= 3.0 * (Open - Low)).",
            "Market advance/decline breadth is >= 65% advancing.",
            "A shallow consolidation flag forms: 3 to 6 bars where pullbacks do not exceed 38.2% of the session move."
        ],
        confirmation_rules=[
            "5-minute close above the consolidation flag high.",
            "Breakout bar closes near its high (upper 25% of candle range)."
        ],
        invalidation_rules=[
            "Close below the lowest low of the consolidation flag.",
            "Time exceeds 14:30 IST."
        ],
        target_selection_rule="Flag Pole length (prior impulse) projected from breakout level.",
        stop_loss_rule="Lowest low of the consolidation flag minus 1 tick (₹0.05).",
        max_holding_bars=50,
        is_validated=False,
        validation=StrategyValidationSummary(
            strategy_id="MOMENTUM_CONTINUATION",
            strategy_version="1.9.0",
            lifecycle_status=StrategyLifecycleStatus.UNTESTED,
            untested_reason="Awaiting multi-month walk-forward backtest verification."
        )
    )
}


class StrategyRegistryManager:
    @classmethod
    def get_strategy(cls, strategy_id: str) -> Optional[StrategyDefinition]:
        return STRATEGY_REGISTRY.get(strategy_id.upper())

    @classmethod
    def get_all_strategies(cls) -> List[StrategyDefinition]:
        return list(STRATEGY_REGISTRY.values())

    @classmethod
    def get_compatible_strategies(cls, market_regime: str) -> List[StrategyDefinition]:
        reg = market_regime.upper()
        return [s for s in STRATEGY_REGISTRY.values() if reg in s.compatible_regimes]

    @classmethod
    def record_validation(cls, strategy_id: str, summary: StrategyValidationSummary):
        strat = STRATEGY_REGISTRY.get(strategy_id.upper())
        if strat:
            strat.validation = summary
            strat.lifecycle_status = summary.lifecycle_status
            strat.is_validated = summary.is_live_eligible
