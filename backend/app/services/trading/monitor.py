import os
import json
import datetime
import logging
from typing import Dict, List, Optional
from pydantic import BaseModel
from backend.app.services.advisor.fee_engine import GrowwFeeEngine

logger = logging.getLogger("orderflow.monitor")


class TradeAlert(BaseModel):
    timestamp: datetime.datetime
    symbol: str
    event_type: str  # 'ENTRY_TRIGGER', 'TARGET_ALERT', 'SL_ALERT', 'INVALIDATED', 'SQUARE_OFF_WARNING', 'STALE_DATA', 'ACTIVE_TRADE', 'EXIT_RECORDED'
    message: str


class MonitoredTrade(BaseModel):
    trade_id: str
    plan_id: str
    symbol: str
    direction: str = "LONG"
    status: str  # 'WAITING_FOR_ENTRY', 'ENTRY_CONFIRMED', 'ACTIVE_TRADE', 'TARGET_ALERT', 'SL_ALERT', 'COMPLETED', 'INVALIDATED'
    strategy_id: str = "OB_RETEST"
    market_regime: str = "BULLISH_TREND"
    sector: str = "GENERAL"
    environment: str = "LIVE"  # 'LIVE', 'PAPER', 'TEST'
    planned_entry: float
    actual_entry: Optional[float] = None
    target_price: float
    stop_loss_price: float
    quantity: int
    capital_allocated: float
    current_price: Optional[float] = None
    distance_to_target_pct: Optional[float] = None
    distance_to_stop_pct: Optional[float] = None
    trade_duration_minutes: int = 0
    square_off_deadline: str = "15:15 IST"
    entry_time: Optional[datetime.datetime] = None
    exit_time: Optional[datetime.datetime] = None
    exit_price: Optional[float] = None
    gross_pnl: float = 0.0
    brokerage_and_taxes: float = 0.0
    net_pnl: float = 0.0
    exit_reason: Optional[str] = None


class TradeLifecycleMonitor:
    """
    Manages live trade state machine transitions, disk persistence,
    idempotent plan tracking, and synchronized atomic recording to the Trading Journal.
    """

    def __init__(self, storage_path: Optional[str] = None):
        self._storage_path = storage_path or os.path.join(
            os.path.dirname(__file__), "..", "..", "..", "data", "active_monitored_trades.json"
        )
        self.active_trades: Dict[str, MonitoredTrade] = {}
        self.alerts_history: List[TradeAlert] = []
        self._load_from_disk()

    def _load_from_disk(self):
        if os.path.exists(self._storage_path):
            try:
                with open(self._storage_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    for item in data:
                        t = MonitoredTrade(**item)
                        # Only restore active or unclosed trades
                        if t.status in ("WAITING_FOR_ENTRY", "ENTRY_CONFIRMED", "ACTIVE_TRADE", "TARGET_ALERT", "SL_ALERT"):
                            self.active_trades[t.trade_id] = t
                logger.info(f"Restored {len(self.active_trades)} active trades from persistent storage.")
            except Exception as e:
                logger.error(f"Failed to load monitored trades: {e}")

    def _save_to_disk(self):
        # Filter out transient test records from production persistence
        try:
            os.makedirs(os.path.dirname(self._storage_path), exist_ok=True)
            non_test_trades = [
                t.model_dump(mode="json")
                for t in self.active_trades.values()
                if t.environment != "TEST" and not t.symbol.startswith("TEST")
            ]
            with open(self._storage_path, "w", encoding="utf-8") as f:
                json.dump(non_test_trades, f, indent=2)
        except Exception as e:
            logger.error(f"Failed to save monitored trades: {e}")

    def start_monitoring_plan(
        self,
        plan_id: str,
        symbol: str,
        entry_price: float,
        target_price: float,
        stop_loss_price: float,
        quantity: int,
        capital: float,
        strategy_id: str = "OB_RETEST",
        market_regime: str = "BULLISH_TREND",
        sector: str = "GENERAL",
        environment: str = "LIVE"
    ) -> MonitoredTrade:
        # Idempotency check: prevent duplicate trade creation for the same active plan
        for existing in self.active_trades.values():
            if existing.plan_id == plan_id and existing.status in (
                "WAITING_FOR_ENTRY", "ENTRY_CONFIRMED", "ACTIVE_TRADE", "TARGET_ALERT", "SL_ALERT"
            ):
                return existing

        trade_id = f"TRD_{symbol}_{datetime.datetime.now().strftime('%H%M%S')}"
        trade = MonitoredTrade(
            trade_id=trade_id,
            plan_id=plan_id,
            symbol=symbol,
            direction="LONG",
            status="WAITING_FOR_ENTRY",
            strategy_id=strategy_id,
            market_regime=market_regime,
            sector=sector,
            environment=environment,
            planned_entry=entry_price,
            target_price=target_price,
            stop_loss_price=stop_loss_price,
            quantity=quantity,
            capital_allocated=capital,
            current_price=entry_price,
            distance_to_target_pct=round(((target_price - entry_price) / entry_price) * 100.0, 2),
            distance_to_stop_pct=round(((entry_price - stop_loss_price) / entry_price) * 100.0, 2)
        )
        self.active_trades[trade_id] = trade
        self._add_alert(symbol, "WAITING_FOR_ENTRY", f"Monitoring {symbol} for pullback to entry zone ₹{entry_price:.2f}.")
        if environment != "TEST":
            self._save_to_disk()
        return trade

    def process_tick(self, symbol: str, current_price: float):
        """Updates trade states based on live price updates"""
        updated = False
        for trade in list(self.active_trades.values()):
            if trade.symbol != symbol:
                continue

            trade.current_price = current_price

            # Update distance meters
            if current_price > 0:
                trade.distance_to_target_pct = round(((trade.target_price - current_price) / current_price) * 100.0, 2)
                trade.distance_to_stop_pct = round(((current_price - trade.stop_loss_price) / current_price) * 100.0, 2)

            if trade.entry_time:
                delta = datetime.datetime.now(datetime.timezone.utc) - trade.entry_time
                trade.trade_duration_minutes = int(delta.total_seconds() // 60)

            if trade.status == "WAITING_FOR_ENTRY":
                # Check entry trigger: price enters within 0.25% of planned entry
                if abs(current_price - trade.planned_entry) <= (trade.planned_entry * 0.0025):
                    trade.status = "ENTRY_CONFIRMED"
                    self._add_alert(
                        symbol,
                        "ENTRY_TRIGGER",
                        f"Entry zone reached at ₹{current_price:.2f}. Place order in broker app and confirm fill."
                    )
                    updated = True
                elif current_price <= trade.stop_loss_price:
                    trade.status = "INVALIDATED"
                    self._add_alert(
                        symbol,
                        "INVALIDATED",
                        f"Setup invalidated: price breached stop-loss level ₹{trade.stop_loss_price:.2f} before entry."
                    )
                    updated = True

            elif trade.status == "ACTIVE_TRADE":
                entry_p = trade.actual_entry or trade.planned_entry
                trade.gross_pnl = round((current_price - entry_p) * trade.quantity, 2)
                fee_calc = GrowwFeeEngine.calculate_charges(
                    quantity=trade.quantity,
                    buy_price=entry_p,
                    sell_price=current_price
                )
                trade.brokerage_and_taxes = fee_calc.total_charges
                trade.net_pnl = fee_calc.net_pnl

                # Alert on Target Reached (Never auto-executes real funds; raises alert for user confirmation)
                if current_price >= trade.target_price:
                    trade.status = "TARGET_ALERT"
                    self._add_alert(
                        symbol,
                        "TARGET_ALERT",
                        f"Target ₹{trade.target_price:.2f} reached at ₹{current_price:.2f}! Place exit order in broker app and confirm exit."
                    )
                    updated = True

                # Alert on Stop-Loss Reached
                elif current_price <= trade.stop_loss_price:
                    trade.status = "SL_ALERT"
                    self._add_alert(
                        symbol,
                        "SL_ALERT",
                        f"Stop loss ₹{trade.stop_loss_price:.2f} breached at ₹{current_price:.2f}! Place exit order immediately."
                    )
                    updated = True

        if updated and trade.environment != "TEST":
            self._save_to_disk()

    def record_manual_entry(self, trade_id: str, actual_price: float, actual_quantity: Optional[int] = None) -> Optional[MonitoredTrade]:
        trade = self.active_trades.get(trade_id)
        if trade:
            trade.actual_entry = actual_price
            if actual_quantity and actual_quantity > 0:
                trade.quantity = actual_quantity
            trade.entry_time = datetime.datetime.now(datetime.timezone.utc)
            trade.status = "ACTIVE_TRADE"
            self._add_alert(trade.symbol, "ACTIVE_TRADE", f"Live entry confirmed at ₹{actual_price:.2f} for {trade.quantity} share(s). Live position active.")
            if trade.environment != "TEST":
                self._save_to_disk()
            return trade
        return None

    def record_manual_exit(self, trade_id: str, actual_exit_price: float, reason: str = "MANUAL_EXIT") -> Optional[MonitoredTrade]:
        trade = self.active_trades.get(trade_id)
        if trade:
            trade.exit_price = actual_exit_price
            trade.exit_time = datetime.datetime.now(datetime.timezone.utc)
            trade.status = "COMPLETED"
            entry_p = trade.actual_entry or trade.planned_entry
            trade.gross_pnl = round((actual_exit_price - entry_p) * trade.quantity, 2)
            fee_res = GrowwFeeEngine.calculate_charges(
                quantity=trade.quantity,
                buy_price=entry_p,
                sell_price=actual_exit_price
            )
            trade.brokerage_and_taxes = fee_res.total_charges
            trade.net_pnl = fee_res.net_pnl
            trade.exit_reason = reason
            self._add_alert(trade.symbol, "EXIT_RECORDED", f"Trade exited at ₹{actual_exit_price:.2f}. Net PnL: ₹{trade.net_pnl:.2f}.")
            
            # Forward to journal ledger
            self._forward_to_journal(trade)
            
            # Remove completed trade from active positions count
            self.active_trades.pop(trade_id, None)
            
            if trade.environment != "TEST":
                self._save_to_disk()
            return trade
        return None

    def _forward_to_journal(self, trade: MonitoredTrade):
        """Dispatches single authoritative completed trade to persistent journal ledger"""
        if trade.environment == "TEST" or trade.symbol.startswith("TEST"):
            return  # Never contaminate live journal with test data
            
        try:
            from backend.app.api.v1.journal import record_trade_to_journal
            record_trade_to_journal(
                trade_id=trade.trade_id,
                symbol=trade.symbol,
                strategy_id=trade.strategy_id,
                market_regime=trade.market_regime,
                sector=trade.sector,
                quantity=trade.quantity,
                planned_entry=trade.planned_entry,
                actual_entry=trade.actual_entry or trade.planned_entry,
                actual_exit=trade.exit_price or trade.target_price,
                gross_pnl=trade.gross_pnl,
                brokerage_and_taxes=trade.brokerage_and_taxes,
                net_pnl=trade.net_pnl,
                exit_reason=trade.exit_reason or "COMPLETED",
                environment=trade.environment,
                notes=f"Confirmed exit via Live Monitor: {trade.exit_reason}"
            )
        except Exception as e:
            logger.error(f"Failed to forward trade to journal: {e}")

    def _add_alert(self, symbol: str, event_type: str, message: str):
        alert = TradeAlert(
            timestamp=datetime.datetime.now(datetime.timezone.utc),
            symbol=symbol,
            event_type=event_type,
            message=message
        )
        self.alerts_history.append(alert)
        if len(self.alerts_history) > 100:
            self.alerts_history.pop(0)


trade_monitor = TradeLifecycleMonitor()
