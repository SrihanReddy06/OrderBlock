from typing import Optional, List
from backend.app.services.quant.strategies.base import BaseStrategy
from backend.app.services.quant.backtesting.events import MarketEvent, SignalEvent


class VWAPPullbackStrategy(BaseStrategy):
    """
    Institutional VWAP Pullback:
    1. Computes running volume-weighted average price (VWAP) strictly from session open.
    2. Trend confirmation: current VWAP > VWAP 3 bars ago and price > VWAP.
    3. Pullback: Bar low touches VWAP zone (Low <= VWAP * 1.002) and closes back above VWAP with lower wick.
    """

    def __init__(self):
        super().__init__(strategy_id="VWAP_PULLBACK", name="Institutional VWAP Pullback")
        self.cum_vol: int = 0
        self.cum_pv: float = 0.0
        self.vwaps: List[float] = []

    def reset(self):
        self.session_bars = []
        self.cum_vol = 0
        self.cum_pv = 0.0
        self.vwaps = []

    def on_market_event(self, event: MarketEvent) -> Optional[SignalEvent]:
        self.bars_history.append(event)
        self.session_bars.append(event)
        bars = self.bars_history
        idx = len(bars) - 1

        # Causal VWAP calculation strictly from session open
        tp = (event.high + event.low + event.close) / 3.0
        v = max(1, event.volume)
        self.cum_vol += v
        self.cum_pv += tp * v
        curr_vwap = round(self.cum_pv / self.cum_vol, 2)
        self.vwaps.append(curr_vwap)

        if len(self.vwaps) < 4:
            return None

        # Uptrend: VWAP sloping upward relative to 3 bars prior
        v_prev = self.vwaps[-4]
        if curr_vwap > v_prev:
            # Pullback touch: bar low penetrates VWAP and closes above
            if event.low <= curr_vwap * 1.002 and event.close >= curr_vwap:
                # Rejection tail verification
                bar_range = max(0.01, event.high - event.low)
                tail = min(event.open, event.close) - event.low
                if (tail / bar_range) >= 0.25 or event.close >= event.open:
                    risk = max(event.close * 0.006, event.close - (event.low - 0.10))
                    target = round(event.close + risk * 2.8, 2)
                    sl = round(event.close - risk, 2)

                    return SignalEvent(
                        timestamp=event.timestamp,
                        symbol=event.symbol,
                        strategy_id=self.strategy_id,
                        direction="LONG",
                        target_price=target,
                        stop_loss_price=sl,
                        zone_entry_price=event.close,
                        signal_bar_idx=event.bar_index
                    )

        return None

    def validate_signal(self, signal: SignalEvent) -> bool:
        return signal.target_price > signal.zone_entry_price > signal.stop_loss_price

    def invalidate_signal(self, signal: SignalEvent) -> bool:
        if not self.bars_history:
            return False
        return self.bars_history[-1].close < signal.stop_loss_price
