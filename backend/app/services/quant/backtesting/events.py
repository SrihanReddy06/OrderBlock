import datetime
from enum import Enum
from typing import Optional, Dict, Any
from pydantic import BaseModel, Field


class EventType(str, Enum):
    MARKET = "MARKET"
    SIGNAL = "SIGNAL"
    ORDER = "ORDER"
    FILL = "FILL"


class Event(BaseModel):
    timestamp: datetime.datetime
    event_type: EventType


class MarketEvent(Event):
    event_type: EventType = EventType.MARKET
    symbol: str
    open: float
    high: float
    low: float
    close: float
    volume: int
    vwap: float
    bar_index: int
    is_session_open: bool = False
    is_session_close: bool = False
    datetime_ist: str


class SignalEvent(Event):
    event_type: EventType = EventType.SIGNAL
    symbol: str
    strategy_id: str
    direction: str = "LONG"
    target_price: float
    stop_loss_price: float
    zone_entry_price: float
    market_regime: str = "UNKNOWN"
    confidence: float = 1.0
    signal_bar_idx: int


class OrderType(str, Enum):
    MARKET = "MARKET"
    LIMIT = "LIMIT"
    STOP_LOSS = "STOP_LOSS"
    TARGET = "TARGET"


class OrderDirection(str, Enum):
    BUY = "BUY"
    SELL = "SELL"


class OrderEvent(Event):
    event_type: EventType = EventType.ORDER
    order_id: str
    trade_id: str
    symbol: str
    strategy_id: str
    order_type: OrderType
    direction: OrderDirection
    quantity: int
    target_price: float
    stop_loss_price: float
    limit_price: Optional[float] = None
    market_regime: str = "UNKNOWN"
    is_out_of_sample: bool = False


class FillEvent(Event):
    event_type: EventType = EventType.FILL
    fill_id: str
    order_id: str
    trade_id: str
    symbol: str
    strategy_id: str
    direction: OrderDirection
    quantity: int
    fill_price: float
    commission: float
    statutory_taxes: float
    slippage: float
    total_charges: float
    exit_reason: str = "ENTRY"  # 'ENTRY', 'TARGET_HIT', 'STOP_LOSS_HIT', 'TIME_SQUARE_OFF', 'CONSERVATIVE_CONFLICT_SL'
    gross_pnl: float = 0.0
    net_pnl: float = 0.0
    market_regime: str = "UNKNOWN"
    is_out_of_sample: bool = False
