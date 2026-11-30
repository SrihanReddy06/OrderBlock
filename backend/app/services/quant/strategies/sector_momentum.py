from typing import Optional
from backend.app.services.quant.strategies.base import BaseStrategy
from backend.app.services.quant.backtesting.events import MarketEvent, SignalEvent


class SectorMomentumStrategy(BaseStrategy):
    """
    Sector Momentum Strategy:
    1. Tracks stock momentum relative to sector flow or session expansion.
    2. Breakout: Bar closes above recent 12-bar swing high with volume confirmation.
    3. Target = entry + 2.0x risk; Stop Loss = prior swing low - 0.05.
    """

    def __init__(self):
        super().__init__(strategy_id="SECTOR_MOMENTUM", name="Sector Rotation Momentum Breakout")
        self.session_open: Optional[float] = None

    def reset(self):
        self.session_bars = []
        self.session_open = None

    def on_market_event(self, event: MarketEvent) -> Optional[SignalEvent]:
        self.bars_history.append(event)
        self.session_bars.append(event)
        bars = self.session_bars
        idx = len(bars) - 1

        if self.session_open is None:
            self.session_open = event.open

        if idx < 12:
            return None

        # Look back over recent 10 bars
        prior_high = max(b.high for b in bars[idx - 10:idx])
        prior_low = min(b.low for b in bars[idx - 10:idx])

        # Decisive close above prior swing high
        if event.close > prior_high:
            avg_vol = sum(b.volume for b in bars[idx - 5:idx]) / 5.0
            if event.volume >= avg_vol * 1.1 or event.close > event.open:
                risk = max(event.close * 0.006, event.close - prior_low)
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
