import datetime
from typing import Dict, List, Optional, Tuple, Iterator
from backend.app.services.quant.backtesting.events import MarketEvent


class MarketDataHandler:
    """
    Chronological multi-symbol historical market data streamer.
    Sorts all bars across the entire universe by timestamp, guaranteeing
    that events are processed in strict historical order with zero lookahead bias.
    """
    _cached_event_stream: Optional[List[MarketEvent]] = None
    _cached_universe_key: Optional[int] = None

    def __init__(self, candles_by_symbol: Dict[str, List[Dict]]):
        self.candles_by_symbol = candles_by_symbol
        self.events: List[MarketEvent] = []
        self._current_idx = 0
        self.symbols = list(candles_by_symbol.keys())
        self.history_by_symbol: Dict[str, List[MarketEvent]] = {s: [] for s in self.symbols}
        self._compile_event_stream()

    def _compile_event_stream(self):
        """Builds a single chronologically unified sequence across all instruments with memory caching"""
        universe_key = sum(len(b) for b in self.candles_by_symbol.values())
        if (MarketDataHandler._cached_universe_key == universe_key and 
            MarketDataHandler._cached_event_stream is not None):
            self.events = MarketDataHandler._cached_event_stream
            return

        raw_events: List[MarketEvent] = []

        for symbol, bars in self.candles_by_symbol.items():
            session_bars: Dict[str, List[Dict]] = {}
            for b in bars:
                s_date = b.get("datetime_ist", "")[:10]
                session_bars.setdefault(s_date, []).append(b)

            for s_date, b_list in session_bars.items():
                total_in_session = len(b_list)
                for idx, b in enumerate(b_list):
                    # Validate basic physical candle constraints
                    o = float(b["open"])
                    h = float(b["high"])
                    l = float(b["low"])
                    c = float(b["close"])
                    v = int(b.get("volume", 0))

                    # Enforce valid candle geometry
                    h = max(h, max(o, c))
                    l = min(l, min(o, c))

                    # Parse timestamp fast using direct integer construction
                    dt_str = b.get("datetime_ist", "")
                    try:
                        dt = datetime.datetime(
                            int(dt_str[0:4]), int(dt_str[5:7]), int(dt_str[8:10]),
                            int(dt_str[11:13]), int(dt_str[14:16]), int(dt_str[17:19])
                        )
                    except Exception:
                        dt = datetime.datetime.now(datetime.timezone.utc)

                    evt = MarketEvent(
                        timestamp=dt,
                        symbol=symbol,
                        open=round(o, 2),
                        high=round(h, 2),
                        low=round(l, 2),
                        close=round(c, 2),
                        volume=max(0, v),
                        vwap=round(float(b.get("vwap", (o + h + l + c) / 4.0)), 2),
                        bar_index=idx,
                        is_session_open=(idx == 0),
                        is_session_close=(idx == total_in_session - 1),
                        datetime_ist=dt_str
                    )
                    raw_events.append(evt)

        # Sort strictly by (datetime_ist, symbol) for deterministic chronological order
        raw_events.sort(key=lambda e: (e.datetime_ist[:19], e.symbol))
        self.events = raw_events
        MarketDataHandler._cached_event_stream = raw_events
        MarketDataHandler._cached_universe_key = universe_key

    @property
    def total_events(self) -> int:
        return len(self.events)

    def has_next(self) -> bool:
        return self._current_idx < len(self.events)

    def next_event(self) -> Optional[MarketEvent]:
        if not self.has_next():
            return None
        event = self.events[self._current_idx]
        self._current_idx += 1
        self.history_by_symbol[event.symbol].append(event)
        return event

    def get_as_of_history(self, symbol: str, lookback: Optional[int] = None) -> List[MarketEvent]:
        """Returns history for symbol up to current timestamp (strictly causal)"""
        hist = self.history_by_symbol.get(symbol, [])
        if lookback is not None:
            return hist[-lookback:]
        return hist
