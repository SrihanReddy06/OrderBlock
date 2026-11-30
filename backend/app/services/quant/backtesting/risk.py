import uuid
import datetime
from typing import Optional
from backend.app.services.advisor.capital_solver import CapitalSolver
from backend.app.services.quant.backtesting.events import (
    SignalEvent, OrderEvent, OrderType, OrderDirection
)
from backend.app.services.quant.backtesting.portfolio import PortfolioManager


class RiskManager:
    """
    Risk Manager enforcing strictly user-defined risk bounds:
    - Never artificially increases risk budget.
    - Strictly checks that position cost does not exceed available unallocated cash.
    - Strictly checks that stop-loss risk does not exceed configured risk percentage.
    - Enforces discrete whole-share integer quantities (Q >= 1).
    """

    def __init__(
        self,
        risk_pct: float = 1.0,
        min_net_rr: float = 1.50,
        broker_name: str = "GROWW",
        slippage_bps: float = 5.0
    ):
        self.risk_pct = risk_pct
        self.min_net_rr = min_net_rr
        self.broker_name = broker_name
        self.slippage_bps = slippage_bps

    def evaluate_signal(
        self,
        signal: SignalEvent,
        portfolio: PortfolioManager,
        current_market_price: float,
        is_out_of_sample: bool = False
    ) -> Optional[OrderEvent]:
        """
        Evaluates incoming SignalEvent against portfolio buying power and risk budget.
        Returns OrderEvent if compliant with all constraints, or None if rejected.
        """
        available_cash = portfolio.available_buying_power
        if available_cash <= 0:
            return None  # No available buying power

        entry_ref = signal.zone_entry_price if signal.zone_entry_price > 0 else current_market_price

        # Exact whole-share sizing without artificial risk budget floors!
        sizing = CapitalSolver.solve(
            available_capital=available_cash,
            entry_price=entry_ref,
            target_price=signal.target_price,
            stop_loss_price=signal.stop_loss_price,
            risk_pct=self.risk_pct,
            risk_rupees=None,  # Do NOT override with arbitrary floor
            broker_name=self.broker_name,
            slippage_bps=self.slippage_bps,
            min_net_rr=self.min_net_rr
        )

        if not sizing.is_eligible or sizing.allocated_quantity < 1:
            return None  # Cannot allocate whole shares satisfying budget

        order_id = f"ORD_{signal.symbol}_{uuid.uuid4().hex[:8].upper()}"
        trade_id = f"TRD_{signal.symbol}_{signal.timestamp.strftime('%Y%m%d_%H%M%S')}"

        return OrderEvent(
            timestamp=signal.timestamp,
            order_id=order_id,
            trade_id=trade_id,
            symbol=signal.symbol,
            strategy_id=signal.strategy_id,
            order_type=OrderType.LIMIT,
            direction=OrderDirection.BUY,
            quantity=sizing.allocated_quantity,
            target_price=signal.target_price,
            stop_loss_price=signal.stop_loss_price,
            limit_price=entry_ref,
            market_regime=signal.market_regime,
            is_out_of_sample=is_out_of_sample
        )
