from typing import Dict, Type
from backend.app.services.quant.strategies.base import BaseStrategy
from backend.app.services.quant.strategies.order_block_retest import OrderBlockRetestStrategy
from backend.app.services.quant.strategies.opening_range_breakout import OpeningRangeBreakoutStrategy
from backend.app.services.quant.strategies.vwap_pullback import VWAPPullbackStrategy
from backend.app.services.quant.strategies.sector_momentum import SectorMomentumStrategy
from backend.app.services.quant.strategies.liquidity_sweep import LiquiditySweepStrategy
from backend.app.services.quant.strategies.momentum_continuation import MomentumContinuationStrategy

STRATEGY_CLASSES: Dict[str, Type[BaseStrategy]] = {
    "OB_RETEST": OrderBlockRetestStrategy,
    "ORB": OpeningRangeBreakoutStrategy,
    "VWAP_PULLBACK": VWAPPullbackStrategy,
    "SECTOR_MOMENTUM": SectorMomentumStrategy,
    "LIQUIDITY_SWEEP": LiquiditySweepStrategy,
    "MOMENTUM_CONTINUATION": MomentumContinuationStrategy
}


def create_strategy(strategy_id: str) -> BaseStrategy:
    s_id = strategy_id.upper()
    cls = STRATEGY_CLASSES.get(s_id, OrderBlockRetestStrategy)
    return cls()
