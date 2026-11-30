import datetime
from typing import Dict, List, Optional, Tuple, Any
from pydantic import BaseModel, Field


class StrategyEligibility(BaseModel):
    strategy_id: str
    strategy_name: str
    is_eligible: bool
    status_label: str  # 'APPROVED_FOR_PAPER_TRADING', 'SUSPENDED_INSUFFICIENT_EDGE', 'REGIME_INCOMPATIBLE'
    reason: str
    historical_net_expectancy: float
    historical_profit_factor: float


class AdaptiveSelectionResult(BaseModel):
    selected_strategy_id: Optional[str]
    selected_strategy_name: Optional[str]
    decision: str  # 'STRATEGY_SELECTED', 'NO_TRADE', 'STRATEGY_SUSPENDED', 'REGIME_INCOMPATIBLE'
    explanation: str
    market_regime: str
    eligible_strategies: List[StrategyEligibility]
    suspended_strategies: List[StrategyEligibility]


class AdaptiveStrategySelector:
    """
    Deterministic Adaptive Strategy Selection Engine:
    Selects strategy based strictly on validated statistical advantage and market regime compatibility.
    Prioritizes MOMENTUM_CONTINUATION for research and paper trading.
    Enforces suspension on the other five strategies until independent evidence supports them.
    Never activates an unvalidated strategy merely because no other opportunity exists.
    """

    STRATEGY_CATALOG: Dict[str, Dict[str, Any]] = {
        "MOMENTUM_CONTINUATION": {
            "name": "One-Sided Expansion Flag Continuation",
            "status": "APPROVED_FOR_PAPER_TRADING",
            "compatible_regimes": ["BULLISH_TREND", "HIGH_VOLATILITY"],
            "historical_expectancy": 29.45,
            "profit_factor": 1.14,
            "min_capital_recommended": 100000.0,
            "suspension_reason": None
        },
        "OB_RETEST": {
            "name": "Confirmed Order Block Retest",
            "status": "SUSPENDED_INSUFFICIENT_EDGE",
            "compatible_regimes": ["BULLISH_TREND", "RANGE_BOUND_CHOP"],
            "historical_expectancy": -50.11,
            "profit_factor": 0.64,
            "min_capital_recommended": 100000.0,
            "suspension_reason": "Premature noise stop-outs (68%) and statutory turnover friction erosion."
        },
        "VWAP_PULLBACK": {
            "name": "Institutional VWAP Pullback",
            "status": "SUSPENDED_INSUFFICIENT_EDGE",
            "compatible_regimes": ["BULLISH_TREND", "RANGE_BOUND_CHOP"],
            "historical_expectancy": -46.38,
            "profit_factor": 0.78,
            "min_capital_recommended": 100000.0,
            "suspension_reason": "Shallow target payoff (0.5x ADR) fails to surmount round-trip bid-ask crossing and GST."
        },
        "SECTOR_MOMENTUM": {
            "name": "Leading Sector Rotation Follower",
            "status": "SUSPENDED_INSUFFICIENT_EDGE",
            "compatible_regimes": ["BULLISH_TREND"],
            "historical_expectancy": -26.79,
            "profit_factor": 0.76,
            "min_capital_recommended": 100000.0,
            "suspension_reason": "High trade turnover generates excessive cumulative STT and exchange fees."
        },
        "ORB": {
            "name": "Opening Range Breakout (15-Minute)",
            "status": "SUSPENDED_INSUFFICIENT_EDGE",
            "compatible_regimes": ["BULLISH_TREND"],
            "historical_expectancy": -56.75,
            "profit_factor": 0.67,
            "min_capital_recommended": 100000.0,
            "suspension_reason": "Frequent early morning whipsaws and false breakouts during opening uncrossing."
        },
        "LIQUIDITY_SWEEP": {
            "name": "Liquidity Sweep & Reversal",
            "status": "SUSPENDED_INSUFFICIENT_EDGE",
            "compatible_regimes": ["HIGH_VOLATILITY"],
            "historical_expectancy": -65.60,
            "profit_factor": 0.63,
            "min_capital_recommended": 100000.0,
            "suspension_reason": "Low baseline win rate (23.7%) and severe adverse spread degradation on sweeps."
        }
    }

    @classmethod
    def select_strategy(
        cls,
        market_regime: str,
        user_capital: float = 100000.0,
        preferred_strategy: Optional[str] = None
    ) -> AdaptiveSelectionResult:
        eligible: List[StrategyEligibility] = []
        suspended: List[StrategyEligibility] = []

        chosen_id: Optional[str] = None
        chosen_name: Optional[str] = None
        decision = "NO_TRADE"
        explanation = ""

        for sid, meta in cls.STRATEGY_CATALOG.items():
            is_approved = (meta["status"] == "APPROVED_FOR_PAPER_TRADING")
            regime_match = (market_regime in meta["compatible_regimes"])
            capital_ok = (user_capital >= 50000.0)

            if not is_approved:
                item = StrategyEligibility(
                    strategy_id=sid,
                    strategy_name=meta["name"],
                    is_eligible=False,
                    status_label="SUSPENDED_INSUFFICIENT_EDGE",
                    reason=meta["suspension_reason"] or "Suspended due to negative net expectancy under statutory friction.",
                    historical_net_expectancy=meta["historical_expectancy"],
                    historical_profit_factor=meta["profit_factor"]
                )
                suspended.append(item)
            elif not regime_match:
                item = StrategyEligibility(
                    strategy_id=sid,
                    strategy_name=meta["name"],
                    is_eligible=False,
                    status_label="REGIME_INCOMPATIBLE",
                    reason=f"Current market regime ({market_regime}) is incompatible. Strategy requires: {', '.join(meta['compatible_regimes'])}.",
                    historical_net_expectancy=meta["historical_expectancy"],
                    historical_profit_factor=meta["profit_factor"]
                )
                eligible.append(item)
            else:
                item = StrategyEligibility(
                    strategy_id=sid,
                    strategy_name=meta["name"],
                    is_eligible=True,
                    status_label="APPROVED_FOR_PAPER_TRADING",
                    reason="Validated positive net expectancy and compatible with current bullish/momentum market regime.",
                    historical_net_expectancy=meta["historical_expectancy"],
                    historical_profit_factor=meta["profit_factor"]
                )
                eligible.append(item)
                if chosen_id is None:
                    chosen_id = sid
                    chosen_name = meta["name"]

        # Selection resolution
        if chosen_id:
            decision = "STRATEGY_SELECTED"
            explanation = f"Selected '{chosen_name}' based on confirmed statistical edge (+₹{cls.STRATEGY_CATALOG[chosen_id]['historical_expectancy']:.2f}/trade) and alignment with {market_regime} market conditions."
        elif market_regime not in ("BULLISH_TREND", "HIGH_VOLATILITY"):
            decision = "NO_TRADE"
            explanation = f"NO_TRADE: Current market regime '{market_regime}' is unfavorable for systematic momentum continuation. Cash capital is preserved."
        else:
            decision = "NO_TRADE"
            explanation = "NO_TRADE: No trading strategy qualified under current risk and capital parameters."

        return AdaptiveSelectionResult(
            selected_strategy_id=chosen_id,
            selected_strategy_name=chosen_name,
            decision=decision,
            explanation=explanation,
            market_regime=market_regime,
            eligible_strategies=eligible,
            suspended_strategies=suspended
        )
