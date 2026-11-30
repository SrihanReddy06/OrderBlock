from typing import Optional
from backend.app.services.quant.strategies.base import BaseStrategy
from backend.app.services.quant.backtesting.events import MarketEvent, SignalEvent


class LiquiditySweepStrategy(BaseStrategy):
    """
    Liquidity Sweep & Reversal:
    1. Tracks reference low (e.g. Opening Range Low established in bars 0-2).
    2. Sweep: A subsequent bar pierces below reference low (Low < RefLow) by up to 1.5%.
    3. Reclaim: Closes back decisively above RefLow (Close > RefLow).
    4. Target = Entry + 2.0x risk; Stop Loss = Sweep candle low - 0.10.
    """

    def __init__(self):
        super().__init__(strategy_id="LIQUIDITY_SWEEP", name="Liquidity Sweep & Reversal")
        self.ref_low: Optional[float] = None
        self.sweep_triggered: bool = False

    def reset(self):
        self.session_bars = []
        self.ref_low = None
        self.sweep_triggered = False

    def on_market_event(self, event: MarketEvent) -> Optional[SignalEvent]:
        self.bars_history.append(event)
        self.session_bars.append(event)
        bars = self.session_bars
        idx = len(bars) - 1

        # Establish reference low from the first 3 bars (0, 1, 2)
        if idx == 2:
            self.ref_low = min(bars[0].low, bars[1].low, bars[2].low)
            return None

        if idx >= 3 and self.ref_low is not None and not self.sweep_triggered:
            # Check if bar swept below reference low by up to 1.5% and closed above
            if event.low < self.ref_low and (self.ref_low - event.low) / self.ref_low <= 0.015:
                if event.close > self.ref_low:
                    self.sweep_triggered = True
                    risk = max(event.close * 0.006, event.close - (event.low - 0.10))
                    target = round(event.close + risk * 2.8, 2)
                    sl = round(event.low - 0.10, 2)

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
