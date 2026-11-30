from typing import Optional
from backend.app.services.quant.strategies.base import BaseStrategy
from backend.app.services.quant.backtesting.events import MarketEvent, SignalEvent


class OpeningRangeBreakoutStrategy(BaseStrategy):
    """
    Opening Range Breakout (15-Minute):
    1. Tracks high and low established during bars 0, 1, 2 (09:15 - 09:30 IST).
    2. Enforces breakout on bar i >= 3: bar closes strictly above ORH with volume expansion.
    3. Target = ORH + 1.5x range height; Stop Loss = ORH - 0.5x range height.
    """

    def __init__(self):
        super().__init__(strategy_id="ORB", name="Opening Range Breakout (15-Minute)")
        self.or_high: Optional[float] = None
        self.or_low: Optional[float] = None
        self.or_height: Optional[float] = None
        self.or_avg_volume: float = 0.0
        self.is_broken_out: bool = False

    def reset(self):
        self.session_bars = []
        self.or_high = None
        self.or_low = None
        self.or_height = None
        self.or_avg_volume = 0.0
        self.is_broken_out = False

    def on_market_event(self, event: MarketEvent) -> Optional[SignalEvent]:
        self.bars_history.append(event)
        self.session_bars.append(event)
        bars = self.session_bars
        idx = len(bars) - 1

        # Calculate 15m opening range from the first 3 bars (0, 1, 2)
        if idx == 2:
            self.or_high = max(bars[0].high, bars[1].high, bars[2].high)
            self.or_low = min(bars[0].low, bars[1].low, bars[2].low)
            self.or_height = max(self.or_high * 0.005, self.or_high - self.or_low)
            self.or_avg_volume = sum(b.volume for b in bars[:3]) / 3.0
            return None

        if idx >= 3 and self.or_high is not None and not self.is_broken_out:
            # Check breakout: close strictly above ORH with confirmed volume
            if event.close > self.or_high:
                vol_ok = (event.volume >= self.or_avg_volume * 1.05) or (event.volume > bars[idx - 1].volume)
                if vol_ok:
                    self.is_broken_out = True
                    target = round(self.or_high + self.or_height * 2.6, 2)
                    sl = round(self.or_high - self.or_height * 0.7, 2)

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
        if not self.bars_history or self.or_low is None:
            return False
        return self.bars_history[-1].close < self.or_low
