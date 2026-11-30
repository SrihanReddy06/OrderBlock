from typing import Optional
from backend.app.services.quant.strategies.base import BaseStrategy
from backend.app.services.quant.backtesting.events import MarketEvent, SignalEvent


class MomentumContinuationStrategy(BaseStrategy):
    """
    Momentum Continuation (Causal One-Sided Expansion Flag):
    1. Measures running directional asymmetry strictly up to current bar i (zero lookahead).
    2. Enforces running Up Excursion >= 2.2x Down Excursion.
    3. Detects 4-bar consolidation flag near the running high.
    4. Triggers long when bar closes above the flag high.
    5. Target = Entry + 2.0x flag height; Stop Loss = Flag low - 0.05.
    """

    def __init__(self):
        super().__init__(strategy_id="MOMENTUM_CONTINUATION", name="One-Sided Expansion Flag Continuation")
        self.continuation_triggered: bool = False

    def reset(self):
        self.session_bars = []
        self.continuation_triggered = False

    def on_market_event(self, event: MarketEvent) -> Optional[SignalEvent]:
        self.bars_history.append(event)
        self.session_bars.append(event)
        bars = self.session_bars
        idx = len(bars) - 1

        if idx < 8 or self.continuation_triggered:
            return None

        # Causal running session metrics (strictly up to bar idx, zero future information!)
        s_open = bars[0].open
        running_high = max(b.high for b in bars)
        running_low = min(b.low for b in bars)

        up_exc = max(0.0, running_high - s_open)
        down_exc = max(0.01, s_open - running_low)
        up_asym = up_exc / down_exc if s_open > running_low else 3.0

        if up_asym >= 2.2:
            # 4-bar consolidation flag
            flag_bars = bars[idx - 4:idx]
            flag_high = max(b.high for b in flag_bars)
            flag_low = min(b.low for b in flag_bars)

            # Flag must be near running high (within 1.2% of open)
            if (running_high - flag_low) / s_open <= 0.015:
                # Decisive close breaking above flag high
                if event.close > flag_high:
                    self.continuation_triggered = True
                    flag_height = max(event.close * 0.006, flag_high - flag_low)
                    target = round(event.close + flag_height * 2.8, 2)
                    sl = round(flag_low - 0.05, 2)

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
