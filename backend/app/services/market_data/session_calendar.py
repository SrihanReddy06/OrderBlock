import datetime
from typing import Dict, List, Optional
from pydantic import BaseModel

# Official NSE Trading Holidays for 2026 (indicative calendar)
NSE_HOLIDAYS_2026 = {
    "2026-01-26": "Republic Day",
    "2026-03-03": "Holi",
    "2026-03-20": "Id-Ul-Fitr",
    "2026-04-03": "Good Friday",
    "2026-04-14": "Dr. Baba Saheb Ambedkar Jayanti",
    "2026-05-01": "Maharashtra Day",
    "2026-08-15": "Independence Day",
    "2026-09-04": "Janmashtami",
    "2026-10-02": "Mahatma Gandhi Jayanti",
    "2026-10-20": "Dussehra",
    "2026-11-08": "Diwali Laxmi Pujan",
    "2026-11-24": "Gurunanak Jayanti",  # If applicable or regular session
    "2026-12-25": "Christmas"
}


class MarketSessionInfo(BaseModel):
    current_time_ist: str
    current_date_ist: str
    is_trading_day: bool
    holiday_name: Optional[str] = None
    session_status: str  # 'MARKET_CLOSED', 'PRE_OPEN', 'REGULAR_SESSION_OPEN', 'SQUARE_OFF_WINDOW', 'POST_CLOSE'
    status_label: str    # Human readable label
    is_market_open: bool
    is_intraday_entry_allowed: bool
    square_off_time: str = "15:15 IST"
    session_open_time: str = "09:15 IST"
    session_close_time: str = "15:30 IST"
    minutes_to_square_off: int = 0
    next_session_open_time: Optional[str] = None
    disclaimer: str = "Outside 09:15 - 15:30 IST trading hours, real intraday order executions and entry signals are locked to prevent capital erosion."


class ExchangeCalendarManager:
    """
    Authoritative NSE Market Session and Exchange Calendar Engine.
    Handles exact IST timezone conversion, session transitions, weekend/holiday gates,
    and broker-enforced 15:15 IST intraday MIS square-off rules.
    """

    @classmethod
    def get_ist_now(cls, now_utc: Optional[datetime.datetime] = None) -> datetime.datetime:
        if now_utc is None:
            now_utc = datetime.datetime.now(datetime.timezone.utc)
        elif now_utc.tzinfo is None:
            now_utc = now_utc.replace(tzinfo=datetime.timezone.utc)
        
        # UTC + 5:30 for Indian Standard Time
        ist_offset = datetime.timedelta(hours=5, minutes=30)
        return now_utc + ist_offset

    @classmethod
    def evaluate_session(
        cls,
        now_utc: Optional[datetime.datetime] = None,
        holiday_calendar: Optional[Dict[str, str]] = None
    ) -> MarketSessionInfo:
        ist_now = cls.get_ist_now(now_utc)
        date_str = ist_now.strftime("%Y-%m-%d")
        time_str = ist_now.strftime("%H:%M:%S")
        weekday = ist_now.weekday()  # Monday is 0, Sunday is 6

        holidays = holiday_calendar if holiday_calendar is not None else NSE_HOLIDAYS_2026

        # Check weekend
        if weekday in (5, 6):
            return MarketSessionInfo(
                current_time_ist=time_str,
                current_date_ist=date_str,
                is_trading_day=False,
                holiday_name="Weekend (NSE Closed)",
                session_status="MARKET_CLOSED",
                status_label="Market Closed (Weekend)",
                is_market_open=False,
                is_intraday_entry_allowed=False,
                next_session_open_time="Monday 09:15 IST"
            )

        # Check official trading holiday (excluding weekend)
        if date_str in holidays:
            h_name = holidays[date_str]
            return MarketSessionInfo(
                current_time_ist=time_str,
                current_date_ist=date_str,
                is_trading_day=False,
                holiday_name=h_name,
                session_status="MARKET_CLOSED",
                status_label=f"Market Closed ({h_name})",
                is_market_open=False,
                is_intraday_entry_allowed=False,
                next_session_open_time="Next Trading Day 09:15 IST"
            )

        current_minute_of_day = ist_now.hour * 60 + ist_now.minute

        # 09:00 to 09:15 IST: Pre-Open
        pre_open_start = 9 * 60       # 540
        market_open_min = 9 * 60 + 15 # 555
        entry_cutoff_min = 14 * 60 + 45 # 885 (14:45 IST cutoff for new entries)
        square_off_min = 15 * 60 + 15 # 915 (15:15 IST broker MIS square-off)
        market_close_min = 15 * 60 + 30 # 930 (15:30 IST market close)

        if current_minute_of_day < pre_open_start:
            return MarketSessionInfo(
                current_time_ist=time_str,
                current_date_ist=date_str,
                is_trading_day=True,
                session_status="MARKET_CLOSED",
                status_label="Market Closed (Pre-Session)",
                is_market_open=False,
                is_intraday_entry_allowed=False,
                next_session_open_time=f"Today 09:15 IST"
            )
        elif pre_open_start <= current_minute_of_day < market_open_min:
            return MarketSessionInfo(
                current_time_ist=time_str,
                current_date_ist=date_str,
                is_trading_day=True,
                session_status="PRE_OPEN",
                status_label="Pre-Market Session (Order Accumulation)",
                is_market_open=False,
                is_intraday_entry_allowed=False,
                next_session_open_time="Today 09:15 IST"
            )
        elif market_open_min <= current_minute_of_day < square_off_min:
            mins_left = square_off_min - current_minute_of_day
            entry_ok = current_minute_of_day < entry_cutoff_min
            return MarketSessionInfo(
                current_time_ist=time_str,
                current_date_ist=date_str,
                is_trading_day=True,
                session_status="REGULAR_SESSION_OPEN",
                status_label="Market Open (Live Intraday Trading)",
                is_market_open=True,
                is_intraday_entry_allowed=entry_ok,
                minutes_to_square_off=mins_left
            )
        elif square_off_min <= current_minute_of_day < market_close_min:
            return MarketSessionInfo(
                current_time_ist=time_str,
                current_date_ist=date_str,
                is_trading_day=True,
                session_status="SQUARE_OFF_WINDOW",
                status_label="Square-off Window (15:15 - 15:30 IST)",
                is_market_open=True,
                is_intraday_entry_allowed=False,
                minutes_to_square_off=0
            )
        else: # >= 15:30 IST
            return MarketSessionInfo(
                current_time_ist=time_str,
                current_date_ist=date_str,
                is_trading_day=True,
                session_status="MARKET_CLOSED",
                status_label="Market Closed (Session Ended 15:30 IST)",
                is_market_open=False,
                is_intraday_entry_allowed=False,
                next_session_open_time="Tomorrow 09:15 IST"
            )


session_calendar = ExchangeCalendarManager()
