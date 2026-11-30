from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Any
from backend.app.services.quant.backtesting.events import MarketEvent, SignalEvent


class BaseStrategy(ABC):
    """
    Unified Deterministic Strategy Interface:
    Standard interface consumed identically by Historical Backtesting,
    Market Replay, Paper Trading, and Live Trade Advisory.
    Guarantees strict signal parity between historical research and production execution.
    """

    def __init__(self, strategy_id: str, name: str):
        self.strategy_id = strategy_id
        self.name = name
        self.symbol: Optional[str] = None
        self.config: Dict[str, Any] = {}
        self.bars_history: List[MarketEvent] = []
        self.session_bars: List[MarketEvent] = []

    def initialize(self, symbol: str, config: Optional[Dict[str, Any]] = None):
        self.symbol = symbol
        self.config = config or {}
        self.bars_history = []
        self.session_bars = []
        self.reset()

    @abstractmethod
    def reset(self):
        """Clears intraday state between trading sessions"""
        pass

    @abstractmethod
    def on_market_event(self, event: MarketEvent) -> Optional[SignalEvent]:
        """
        Processes a single causal market bar event.
        Must NEVER access future events or unclosed bars.
        Returns SignalEvent if deterministic entry conditions are fulfilled.
        """
        pass

    @abstractmethod
    def validate_signal(self, signal: SignalEvent) -> bool:
        """Validates whether signal remains valid before order placement"""
        pass

    @abstractmethod
    def invalidate_signal(self, signal: SignalEvent) -> bool:
        """Checks if price structure has invalidated the signal"""
        pass
