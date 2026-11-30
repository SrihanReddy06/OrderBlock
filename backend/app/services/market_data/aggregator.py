import datetime
from enum import Enum
from typing import Dict, List, Optional
from pydantic import BaseModel, Field


class DataQualityState(str, Enum):
    VALID = "VALID"
    STALE = "STALE"
    INCOMPLETE = "INCOMPLETE"
    INVALID = "INVALID"
    UNAVAILABLE = "UNAVAILABLE"


class Tick(BaseModel):
    symbol: str
    timestamp: datetime.datetime
    ltp: float
    volume: int
    open_interest: Optional[int] = None
    bid: Optional[float] = None
    ask: Optional[float] = None
    data_quality: DataQualityState = DataQualityState.VALID


class Candle(BaseModel):
    symbol: str
    timeframe: str  # '1m' or '5m'
    timestamp: datetime.datetime  # Bar opening timestamp
    open: float
    high: float
    low: float
    close: float
    volume: int
    vwap: float
    is_closed: bool = False
    data_quality: DataQualityState = DataQualityState.VALID

    def validate_ohlc(self) -> bool:
        """Enforces strictly causal OHLC and volume physical constraints"""
        if self.open <= 0 or self.high <= 0 or self.low <= 0 or self.close <= 0 or self.volume < 0:
            return False
        if self.high < max(self.open, self.close) or self.low > min(self.open, self.close):
            return False
        return True


class CandleAggregator:
    """
    Real-time OHLCV Bar Aggregator syncing live or replay ticks into
    deterministic 1-minute and 5-minute candles based on exchange timestamps.
    """

    def __init__(self, symbol: str):
        self.symbol = symbol
        self.current_1m: Optional[Candle] = None
        self.current_5m: Optional[Candle] = None
        self.completed_1m_bars: List[Candle] = []
        self.completed_5m_bars: List[Candle] = []

        # Running session volume & turnover for true session VWAP
        self.session_cum_volume: int = 0
        self.session_cum_turnover: float = 0.0

    def _floor_timestamp(self, dt: datetime.datetime, minutes: int) -> datetime.datetime:
        discard = datetime.timedelta(
            minutes=dt.minute % minutes,
            seconds=dt.second,
            microseconds=dt.microsecond
        )
        return dt - discard

    def process_tick(self, tick: Tick) -> Dict[str, Optional[Candle]]:
        """
        Ingest a tick. Returns dictionary of any bar completed on this tick:
        {'completed_1m': Candle or None, 'completed_5m': Candle or None}
        """
        result = {"completed_1m": None, "completed_5m": None}

        # Update session VWAP accumulators
        self.session_cum_volume += tick.volume
        self.session_cum_turnover += (tick.ltp * tick.volume)
        session_vwap = (
            round(self.session_cum_turnover / self.session_cum_volume, 2)
            if self.session_cum_volume > 0
            else tick.ltp
        )

        # 1-MINUTE AGGREGATION
        bar_1m_start = self._floor_timestamp(tick.timestamp, 1)
        if self.current_1m is None:
            self.current_1m = Candle(
                symbol=self.symbol,
                timeframe="1m",
                timestamp=bar_1m_start,
                open=tick.ltp,
                high=tick.ltp,
                low=tick.ltp,
                close=tick.ltp,
                volume=tick.volume,
                vwap=session_vwap,
                is_closed=False
            )
        elif tick.timestamp >= self.current_1m.timestamp + datetime.timedelta(minutes=1):
            # Close previous 1m bar
            self.current_1m.is_closed = True
            self.completed_1m_bars.append(self.current_1m)
            result["completed_1m"] = self.current_1m

            # Open new 1m bar
            self.current_1m = Candle(
                symbol=self.symbol,
                timeframe="1m",
                timestamp=bar_1m_start,
                open=tick.ltp,
                high=tick.ltp,
                low=tick.ltp,
                close=tick.ltp,
                volume=tick.volume,
                vwap=session_vwap,
                is_closed=False
            )
        else:
            # Update current 1m bar
            self.current_1m.high = max(self.current_1m.high, tick.ltp)
            self.current_1m.low = min(self.current_1m.low, tick.ltp)
            self.current_1m.close = tick.ltp
            self.current_1m.volume += tick.volume
            self.current_1m.vwap = session_vwap

        # 5-MINUTE AGGREGATION
        bar_5m_start = self._floor_timestamp(tick.timestamp, 5)
        if self.current_5m is None:
            self.current_5m = Candle(
                symbol=self.symbol,
                timeframe="5m",
                timestamp=bar_5m_start,
                open=tick.ltp,
                high=tick.ltp,
                low=tick.ltp,
                close=tick.ltp,
                volume=tick.volume,
                vwap=session_vwap,
                is_closed=False
            )
        elif tick.timestamp >= self.current_5m.timestamp + datetime.timedelta(minutes=5):
            # Close previous 5m bar
            self.current_5m.is_closed = True
            self.completed_5m_bars.append(self.current_5m)
            result["completed_5m"] = self.current_5m

            # Open new 5m bar
            self.current_5m = Candle(
                symbol=self.symbol,
                timeframe="5m",
                timestamp=bar_5m_start,
                open=tick.ltp,
                high=tick.ltp,
                low=tick.ltp,
                close=tick.ltp,
                volume=tick.volume,
                vwap=session_vwap,
                is_closed=False
            )
        else:
            # Update current 5m bar
            self.current_5m.high = max(self.current_5m.high, tick.ltp)
            self.current_5m.low = min(self.current_5m.low, tick.ltp)
            self.current_5m.close = tick.ltp
            self.current_5m.volume += tick.volume
            self.current_5m.vwap = session_vwap

        return result
