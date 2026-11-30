import datetime
from typing import Dict, List, Optional
from pydantic import BaseModel
from backend.app.services.market_data.aggregator import Candle


class SwingPoint(BaseModel):
    bar_index: int
    timestamp: datetime.datetime
    price: float
    point_type: str  # 'HIGH' or 'LOW'


class OrderBlockZone(BaseModel):
    id: str
    symbol: str
    ob_type: str  # 'BULLISH' or 'BEARISH'
    formation_time: datetime.datetime
    confirmation_time: datetime.datetime
    first_retest_time: Optional[datetime.datetime] = None
    invalidation_time: Optional[datetime.datetime] = None
    expiration_time: Optional[datetime.datetime] = None
    session_date: str
    high_boundary: float  # Top edge
    low_boundary: float   # Bottom edge
    zone_entry_z: float   # Z level
    invalidation_level: float  # S1 (Bull) or R1 (Bear)
    has_fvg: bool
    displacement_atr_mult: float
    status: str = "UNTESTED"  # 'UNTESTED', 'RETESTED', 'INVALIDATED', 'EXPIRED'


class SmartMoneyStructureEngine:
    """
    Detects confirmed Swing Points, Breaks of Structure (BoS), Fair Value Gaps (FVG),
    and Bullish / Bearish Order Blocks strictly on completed 5-minute candles.
    Guarantees zero look-ahead bias: swing at bar i is confirmed only after bar i+2 closes.
    """

    def __init__(self, symbol: str):
        self.symbol = symbol
        self.swing_highs: List[SwingPoint] = []
        self.swing_lows: List[SwingPoint] = []
        self.active_order_blocks: List[OrderBlockZone] = []
        self.historical_order_blocks: List[OrderBlockZone] = []

    def compute_atr_14(self, candles: List[Candle], as_of_index: Optional[int] = None) -> float:
        subset = candles if as_of_index is None else candles[:as_of_index + 1]
        if len(subset) < 2:
            return 1.0
        ranges = []
        for i in range(1, len(subset)):
            tr = max(
                subset[i].high - subset[i].low,
                abs(subset[i].high - subset[i-1].close),
                abs(subset[i].low - subset[i-1].close)
            )
            ranges.append(tr)
        period = min(14, len(ranges))
        return round(sum(ranges[-period:]) / period, 2)

    def process_completed_candles(self, candles: List[Candle]) -> List[OrderBlockZone]:
        """
        Processes a series of completed 5m candles.
        Returns list of newly detected or updated Order Blocks.
        """
        if len(candles) < 5:
            return self.active_order_blocks

        # 1. Identify confirmed Swing Highs and Swing Lows (N=2 completed bars)
        # Look at bar k where k <= len(candles) - 3 (so k+1 and k+2 exist)
        for i in range(2, len(candles) - 2):
            c_curr = candles[i]
            # Swing High condition
            if (
                c_curr.high > candles[i-1].high and
                c_curr.high > candles[i-2].high and
                c_curr.high > candles[i+1].high and
                c_curr.high > candles[i+2].high
            ):
                if not any(sp.bar_index == i and sp.point_type == "HIGH" for sp in self.swing_highs):
                    self.swing_highs.append(
                        SwingPoint(bar_index=i, timestamp=c_curr.timestamp, price=c_curr.high, point_type="HIGH")
                    )

            # Swing Low condition
            if (
                c_curr.low < candles[i-1].low and
                c_curr.low < candles[i-2].low and
                c_curr.low < candles[i+1].low and
                c_curr.low < candles[i+2].low
            ):
                if not any(sp.bar_index == i and sp.point_type == "LOW" for sp in self.swing_lows):
                    self.swing_lows.append(
                        SwingPoint(bar_index=i, timestamp=c_curr.timestamp, price=c_curr.low, point_type="LOW")
                    )

        # 2. Chronological Break of Structure (BoS) evaluation
        for eval_idx in range(4, len(candles)):
            curr_bar = candles[eval_idx]
            # Strictly causal ATR up to eval_idx (zero future bar leakage)
            atr = self.compute_atr_14(candles, as_of_index=eval_idx)

            # Bullish BoS: candle body closes above a swing high confirmed prior to eval_idx
            active_highs = [sh for sh in self.swing_highs if sh.bar_index <= eval_idx - 2]
            if active_highs:
                recent_sh = max(active_highs, key=lambda x: x.bar_index)
                if curr_bar.close > recent_sh.price and eval_idx > recent_sh.bar_index:
                    body = abs(curr_bar.close - curr_bar.open)
                    disp_mult = round(body / max(0.1, atr), 2)
                    has_fvg = (eval_idx >= 2) and (curr_bar.low > candles[eval_idx - 2].high)

                    if disp_mult >= 0.9 or has_fvg:
                        # Find originating down-candle prior to displacement
                        for orig_idx in range(eval_idx - 1, max(0, eval_idx - 5), -1):
                            orig_bar = candles[orig_idx]
                            if orig_bar.close <= orig_bar.open:  # Down candle
                                ob_id = f"OB_{self.symbol}_{orig_bar.timestamp.strftime('%Y%m%d_%H%M')}_BULL"
                                if not any(ob.id == ob_id for ob in self.active_order_blocks):
                                    z = orig_bar.high
                                    sl = round(orig_bar.low - max(round(z * 0.0005, 2), 0.10), 2)
                                    new_ob = OrderBlockZone(
                                        id=ob_id,
                                        symbol=self.symbol,
                                        ob_type="BULLISH",
                                        formation_time=orig_bar.timestamp,
                                        confirmation_time=curr_bar.timestamp,
                                        session_date=orig_bar.timestamp.strftime("%Y-%m-%d"),
                                        high_boundary=orig_bar.high,
                                        low_boundary=orig_bar.low,
                                        zone_entry_z=z,
                                        invalidation_level=sl,
                                        has_fvg=has_fvg,
                                        displacement_atr_mult=disp_mult,
                                        status="UNTESTED"
                                    )
                                    self.active_order_blocks.append(new_ob)
                                break

            # Bearish BoS: candle body closes below a swing low confirmed prior to eval_idx
            active_lows = [sl for sl in self.swing_lows if sl.bar_index <= eval_idx - 2]
            if active_lows:
                recent_sl = max(active_lows, key=lambda x: x.bar_index)
                if curr_bar.close < recent_sl.price and eval_idx > recent_sl.bar_index:
                    body = abs(curr_bar.close - curr_bar.open)
                    disp_mult = round(body / max(0.1, atr), 2)
                    has_fvg = (eval_idx >= 2) and (curr_bar.high < candles[eval_idx - 2].low)

                    if disp_mult >= 0.9 or has_fvg:
                        for orig_idx in range(eval_idx - 1, max(0, eval_idx - 5), -1):
                            orig_bar = candles[orig_idx]
                            if orig_bar.close >= orig_bar.open:  # Up candle
                                ob_id = f"OB_{self.symbol}_{orig_bar.timestamp.strftime('%Y%m%d_%H%M')}_BEAR"
                                if not any(ob.id == ob_id for ob in self.active_order_blocks):
                                    z = orig_bar.low
                                    sl = round(orig_bar.high + max(round(z * 0.0005, 2), 0.10), 2)
                                    new_ob = OrderBlockZone(
                                        id=ob_id,
                                        symbol=self.symbol,
                                        ob_type="BEARISH",
                                        formation_time=orig_bar.timestamp,
                                        confirmation_time=curr_bar.timestamp,
                                        session_date=orig_bar.timestamp.strftime("%Y-%m-%d"),
                                        high_boundary=orig_bar.high,
                                        low_boundary=orig_bar.low,
                                        zone_entry_z=z,
                                        invalidation_level=sl,
                                        has_fvg=has_fvg,
                                        displacement_atr_mult=disp_mult,
                                        status="UNTESTED"
                                    )
                                    self.active_order_blocks.append(new_ob)
                                break

        # 3. Update Retest and Invalidation states on all active blocks across subsequent bars
        for ob in self.active_order_blocks:
            if ob.status == "INVALIDATED":
                continue

            for bar in candles:
                if bar.timestamp <= ob.confirmation_time:
                    continue

                if ob.ob_type == "BULLISH":
                    if bar.low <= ob.invalidation_level:
                        ob.status = "INVALIDATED"
                        ob.invalidation_time = bar.timestamp
                        if ob not in self.historical_order_blocks:
                            self.historical_order_blocks.append(ob)
                        break
                    elif bar.low <= ob.high_boundary and bar.high >= ob.low_boundary:
                        if ob.status == "UNTESTED":
                            ob.status = "RETESTED"
                            ob.first_retest_time = bar.timestamp

                elif ob.ob_type == "BEARISH":
                    if bar.high >= ob.invalidation_level:
                        ob.status = "INVALIDATED"
                        ob.invalidation_time = bar.timestamp
                        if ob not in self.historical_order_blocks:
                            self.historical_order_blocks.append(ob)
                        break
                    elif bar.high >= ob.low_boundary and bar.low <= ob.high_boundary:
                        if ob.status == "UNTESTED":
                            ob.status = "RETESTED"
                            ob.first_retest_time = bar.timestamp

        return [ob for ob in self.active_order_blocks if ob.status != "INVALIDATED"]

    def evaluate_live_price(self, current_price: float, current_time: Optional[datetime.datetime] = None) -> List[OrderBlockZone]:
        """
        Evaluates real-time price tick against active Order Block zones.
        Immediately invalidates zones if current price violates invalidation boundary
        (e.g. POLICYBZR dropping below stop-loss), preventing phantom entry recommendations.
        """
        now = current_time or datetime.datetime.now(datetime.timezone.utc)
        for ob in self.active_order_blocks:
            if ob.status == "INVALIDATED":
                continue

            if ob.ob_type == "BULLISH":
                # Invalidation: Price penetrates below S1 invalidation level
                if current_price <= ob.invalidation_level:
                    ob.status = "INVALIDATED"
                    ob.invalidation_time = now
                    if ob not in self.historical_order_blocks:
                        self.historical_order_blocks.append(ob)
                elif current_price <= ob.high_boundary and current_price >= ob.low_boundary:
                    if ob.status == "UNTESTED":
                        ob.status = "RETESTED"
                        ob.first_retest_time = now
            elif ob.ob_type == "BEARISH":
                # Invalidation: Price penetrates above R1 invalidation level
                if current_price >= ob.invalidation_level:
                    ob.status = "INVALIDATED"
                    ob.invalidation_time = now
                    if ob not in self.historical_order_blocks:
                        self.historical_order_blocks.append(ob)
                elif current_price >= ob.low_boundary and current_price <= ob.high_boundary:
                    if ob.status == "UNTESTED":
                        ob.status = "RETESTED"
                        ob.first_retest_time = now

        return [ob for ob in self.active_order_blocks if ob.status != "INVALIDATED"]
