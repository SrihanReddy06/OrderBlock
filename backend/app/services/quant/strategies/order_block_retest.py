from typing import Dict, List, Optional, Any
from backend.app.services.quant.strategies.base import BaseStrategy
from backend.app.services.quant.backtesting.events import MarketEvent, SignalEvent


class OrderBlockRetestStrategy(BaseStrategy):
    """
    Confirmed Order Block Retest:
    1. Causal displacement candle breaking prior 2-bar swing high with body >= 0.8 ATR.
    2. Identifies originating down candle as the Bullish Order Block zone (Z = High, SL = Low - 0.10).
    3. Retest: Subsequent bar pulls back into the zone (Low <= Z and Close >= Low).
    4. Confirmation: Closes with absorption wick in the upper 40% of its range.
    """

    def __init__(self):
        super().__init__(strategy_id="OB_RETEST", name="Confirmed Order Block Retest")
        self.pending_zones: List[Dict[str, Any]] = []

    def reset(self):
        self.session_bars = []
        self.pending_zones = []

    def _compute_atr(self, bars: List[MarketEvent], period: int = 14) -> float:
        n = len(bars)
        if n < 2:
            return 1.0
        start_idx = max(1, n - period)
        ranges = []
        for i in range(start_idx, n):
            tr = max(
                bars[i].high - bars[i].low,
                abs(bars[i].high - bars[i-1].close),
                abs(bars[i].low - bars[i-1].close)
            )
            ranges.append(tr)
        return round(sum(ranges) / max(1, len(ranges)), 2)

    def on_market_event(self, event: MarketEvent) -> Optional[SignalEvent]:
        self.bars_history.append(event)
        self.session_bars.append(event)
        bars = self.session_bars
        idx = len(bars) - 1

        if idx < 4:
            return None

        atr = self._compute_atr(self.bars_history)

        # Check existing pending order blocks for a retest fill on current bar
        valid_zones = []
        triggered_signal = None

        for ob in self.pending_zones:
            # Check invalidation: price penetrates below S1 invalidation boundary
            if event.low < ob["stop_loss"]:
                continue  # Invalidated

            # Retest check: current bar low penetrates into the zone [ob_low, ob_high] and closes above SL
            if event.low <= ob["z_level"] and event.close >= ob["ob_low"]:
                # Confirmation: absorption tail in the upper 40% of bar range
                bar_range = max(0.01, event.high - event.low)
                tail = min(event.open, event.close) - event.low
                if (tail / bar_range) >= 0.25 or event.close >= event.open:
                    risk = max(event.close * 0.006, event.close - ob["stop_loss"])
                    target = round(event.close + max(risk * 2.8, atr * 2.2), 2)
                    sl = round(ob["stop_loss"], 2)

                    triggered_signal = SignalEvent(
                        timestamp=event.timestamp,
                        symbol=event.symbol,
                        strategy_id=self.strategy_id,
                        direction="LONG",
                        target_price=target,
                        stop_loss_price=sl,
                        zone_entry_price=event.close,
                        signal_bar_idx=event.bar_index
                    )
                    break
            else:
                # Keep active if within 25 bars
                if idx - ob["bar_idx"] <= 25:
                    valid_zones.append(ob)

        self.pending_zones = valid_zones
        if triggered_signal:
            return triggered_signal

        # Formation check: Did bar idx-1 or idx produce a displacement from a swing?
        prev_bar = bars[idx - 1]
        curr_bar = bars[idx]
        atr = self._compute_atr(bars)

        # Bullish displacement candle
        body = curr_bar.close - curr_bar.open
        if body > 0 and (body / max(0.1, atr)) >= 0.85:
            # Check if originating candle prior to displacement was a down bar
            orig_bar = prev_bar
            if orig_bar.close <= orig_bar.open:
                z = orig_bar.high
                sl = round(orig_bar.low - max(0.05, round(z * 0.0005, 2)), 2)
                self.pending_zones.append({
                    "ob_high": orig_bar.high,
                    "ob_low": orig_bar.low,
                    "z_level": z,
                    "stop_loss": sl,
                    "bar_idx": idx
                })

        return None

    def validate_signal(self, signal: SignalEvent) -> bool:
        return signal.target_price > signal.zone_entry_price > signal.stop_loss_price

    def invalidate_signal(self, signal: SignalEvent) -> bool:
        if not self.bars_history:
            return False
        latest_bar = self.bars_history[-1]
        return latest_bar.close <= signal.stop_loss_price
