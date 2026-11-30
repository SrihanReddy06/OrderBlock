import datetime
from typing import Dict, Optional
from pydantic import BaseModel
from backend.app.services.market_data.session_calendar import session_calendar, MarketSessionInfo


class DataTelemetrySnapshot(BaseModel):
    status_label: str  # e.g. 'LIVE FEED (ACTIVE)', 'LIVE FEED (MARKET CLOSED)', 'DEMO FEED', 'DATA STALE'
    api_status: str    # 'CONNECTED', 'DISCONNECTED', 'SIMULATION'
    market_session_status: str # 'REGULAR_SESSION_OPEN', 'MARKET_CLOSED', 'SQUARE_OFF_WINDOW', 'PRE_OPEN'
    is_live: bool
    is_market_open: bool
    is_intraday_entry_allowed: bool
    is_stale: bool
    is_recommendation_enabled: bool
    expected_instruments: int
    subscribed_instruments: int
    fresh_quotes_count: int
    missing_instruments_count: int
    market_coverage_pct: float
    last_tick_timestamp: Optional[datetime.datetime]
    last_verified_exchange_time: Optional[str]
    staleness_seconds: float
    active_mode: str
    data_source: str
    session_info: MarketSessionInfo


class MarketTelemetryManager:
    """
    Monitors data feed health, tracks coverage, and enforces safety gates.
    Strictly distinguishes API connection status from NSE Market Session status.
    Outside 09:15 to 15:30 IST, freezes live trade recommendations to preserve capital.
    """

    def __init__(self):
        self.mode = "LIVE"
        self.last_tick_time: Optional[datetime.datetime] = datetime.datetime.now(datetime.timezone.utc)
        self.expected_count: int = 218
        self.subscribed_count: int = 218
        self.quote_timestamps: Dict[str, datetime.datetime] = {}

    def record_tick(self, symbol: str, timestamp: datetime.datetime):
        self.last_tick_time = timestamp
        self.quote_timestamps[symbol] = timestamp

    def set_mode(self, mode: str):
        self.mode = mode

    def get_snapshot(self, current_time: Optional[datetime.datetime] = None) -> DataTelemetrySnapshot:
        now = current_time or datetime.datetime.now(datetime.timezone.utc)
        session_info = session_calendar.evaluate_session(now)

        staleness = (now - self.last_tick_time).total_seconds() if self.last_tick_time else 999.0

        fresh_quotes = sum(1 for ts in self.quote_timestamps.values() if (now - ts).total_seconds() < 120.0)
        missing = max(0, self.expected_count - fresh_quotes)
        coverage = round((fresh_quotes / max(1, self.expected_count)) * 100.0, 1)

        is_stale = staleness > 120.0 and session_info.is_market_open and coverage < 50.0

        # API Status
        if self.mode == "LIVE":
            api_status = "CONNECTED"
            data_source = "Upstox Live Quotes (NSE F&O Equities)"
        elif self.mode == "REPLAY":
            api_status = "SIMULATION"
            data_source = "NSE Historical Replay Clock"
        else:
            api_status = "SIMULATION"
            data_source = "Deterministic Intraday Simulator"

        # Correctly evaluate recommendation gates
        if not session_info.is_market_open:
            status_label = "MARKET CLOSED"
            recom_ok = False
        elif is_stale:
            status_label = "DATA STALE"
            recom_ok = False
        elif self.mode == "LIVE":
            status_label = "LIVE FEED"
            recom_ok = session_info.is_intraday_entry_allowed
        elif self.mode == "REPLAY":
            status_label = "HISTORICAL REPLAY"
            recom_ok = True
        else:
            status_label = "DEMO FEED"
            recom_ok = session_info.is_intraday_entry_allowed

        last_ver_str = session_info.current_date_ist + " " + session_info.current_time_ist + " IST"

        return DataTelemetrySnapshot(
            status_label=status_label,
            api_status=api_status,
            market_session_status=session_info.session_status,
            is_live=(self.mode == "LIVE"),
            is_market_open=session_info.is_market_open,
            is_intraday_entry_allowed=session_info.is_intraday_entry_allowed,
            is_stale=is_stale,
            is_recommendation_enabled=recom_ok,
            expected_instruments=self.expected_count,
            subscribed_instruments=self.subscribed_count,
            fresh_quotes_count=fresh_quotes,
            missing_instruments_count=missing,
            market_coverage_pct=coverage,
            last_tick_timestamp=self.last_tick_time,
            last_verified_exchange_time=last_ver_str,
            staleness_seconds=round(staleness, 1),
            active_mode=self.mode,
            data_source=data_source,
            session_info=session_info
        )


telemetry_manager = MarketTelemetryManager()
