import uuid
import datetime
from typing import Dict, List, Optional, Tuple
from backend.app.services.advisor.fee_engine import GrowwFeeEngine, get_broker_config, FeeConfig
from backend.app.services.quant.backtesting.events import (
    MarketEvent, OrderEvent, FillEvent, OrderDirection, OrderType
)
from backend.app.services.quant.backtesting.portfolio import ActivePosition, PortfolioManager


class ExecutionSimulator:
    """
    Realistic Execution Simulator:
    - 1-bar execution delay (orders submitted on signal bar are filled on subsequent bar open/penetration)
    - Tick size rounding (₹0.05)
    - Instrument-specific bid-ask spread & slippage (applied strictly once per execution)
    - Conservative dual-touch resolution: if candle touches both target and SL, SL is assumed hit!
    - Exact broker fee schedules on entry and exit legs
    """

    def __init__(
        self,
        broker_name: str = "GROWW",
        slippage_multiplier: float = 1.0,
        tick_size: float = 0.05,
        max_holding_bars: int = 40
    ):
        self.broker_name = broker_name
        self.broker_config: FeeConfig = get_broker_config(broker_name)
        self.slippage_multiplier = slippage_multiplier
        self.tick_size = tick_size
        self.max_holding_bars = max_holding_bars
        self.pending_orders: List[OrderEvent] = []

    def submit_order(self, order: OrderEvent):
        self.pending_orders.append(order)

    def process_market_event(
        self,
        market: MarketEvent,
        portfolio: PortfolioManager
    ) -> Tuple[List[FillEvent], List[FillEvent]]:
        """
        Processes pending entry orders and open position exits against current market bar.
        Returns: (entry_fills, exit_fills)
        """
        entry_fills: List[FillEvent] = []
        exit_fills: List[FillEvent] = []

        # 1. Process pending entry orders (1-bar delay check)
        remaining_orders = []
        for ord_evt in self.pending_orders:
            if ord_evt.symbol != market.symbol:
                remaining_orders.append(ord_evt)
                continue

            # Check if current bar can fill order
            nominal_entry = market.open
            is_micro = nominal_entry < 200.0
            spread_ticks = 2 if is_micro else 1
            slippage = round(spread_ticks * self.tick_size * self.slippage_multiplier, 2)
            actual_fill_price = round(nominal_entry + slippage, 2)

            # Calculate entry fees using authoritative broker engine
            buy_charges = GrowwFeeEngine.calculate_leg_charges(
                quantity=ord_evt.quantity,
                price=actual_fill_price,
                is_buy=True,
                config=self.broker_config
            )

            fill_evt = FillEvent(
                timestamp=market.timestamp,
                fill_id=f"FILL_{ord_evt.order_id}_{uuid.uuid4().hex[:4]}",
                order_id=ord_evt.order_id,
                trade_id=ord_evt.trade_id,
                symbol=ord_evt.symbol,
                strategy_id=ord_evt.strategy_id,
                direction=OrderDirection.BUY,
                quantity=ord_evt.quantity,
                fill_price=actual_fill_price,
                commission=buy_charges.brokerage,
                statutory_taxes=round(buy_charges.total_charges - buy_charges.brokerage, 2),
                slippage=round(slippage * ord_evt.quantity, 2),
                total_charges=buy_charges.total_charges,
                exit_reason="ENTRY",
                market_regime=ord_evt.market_regime,
                is_out_of_sample=ord_evt.is_out_of_sample
            )

            # Try to allocate in portfolio
            if portfolio.on_entry_fill(fill_evt, ord_evt.target_price, ord_evt.stop_loss_price):
                entry_fills.append(fill_evt)
            # Order is consumed (either filled or rejected by buying power)

        self.pending_orders = remaining_orders

        # 2. Check open positions for this symbol
        positions_to_close = []
        for trade_id, pos in portfolio.open_positions.items():
            if pos.symbol != market.symbol:
                continue

            # Target & Stop-loss evaluation on current bar
            hit_target = (market.high >= pos.target_price + self.tick_size)
            hit_stop = (market.low <= pos.stop_loss_price)

            is_micro = pos.entry_price < 200.0
            spread_ticks = 2 if is_micro else 1
            slippage = round(spread_ticks * self.tick_size * self.slippage_multiplier, 2)

            exit_reason = None
            nominal_exit = 0.0

            # Conservative dual-touch resolution rule
            if hit_target and hit_stop:
                exit_reason = "CONSERVATIVE_CONFLICT_SL"
                nominal_exit = round(pos.stop_loss_price - slippage, 2)
            elif hit_stop:
                exit_reason = "STOP_LOSS_HIT"
                nominal_exit = round(pos.stop_loss_price - slippage, 2)
            elif hit_target:
                exit_reason = "TARGET_HIT"
                nominal_exit = pos.target_price  # Limit target filled clean
            elif market.is_session_close or pos.holding_bars >= self.max_holding_bars:
                exit_reason = "TIME_SQUARE_OFF"
                nominal_exit = round(market.close - slippage, 2)

            if exit_reason:
                exit_charges = GrowwFeeEngine.calculate_leg_charges(
                    quantity=pos.quantity,
                    price=nominal_exit,
                    is_buy=False,
                    config=self.broker_config
                )
                exit_fill = FillEvent(
                    timestamp=market.timestamp,
                    fill_id=f"EXIT_{pos.trade_id}_{uuid.uuid4().hex[:4]}",
                    order_id=f"ORD_EXIT_{pos.trade_id}",
                    trade_id=pos.trade_id,
                    symbol=pos.symbol,
                    strategy_id=pos.strategy_id,
                    direction=OrderDirection.SELL,
                    quantity=pos.quantity,
                    fill_price=nominal_exit,
                    commission=exit_charges.brokerage,
                    statutory_taxes=round(exit_charges.total_charges - exit_charges.brokerage, 2),
                    slippage=round(slippage * pos.quantity, 2) if exit_reason != "TARGET_HIT" else 0.0,
                    total_charges=exit_charges.total_charges,
                    exit_reason=exit_reason,
                    market_regime=pos.market_regime,
                    is_out_of_sample=pos.is_out_of_sample
                )
                exit_fills.append(exit_fill)

        for e_fill in exit_fills:
            portfolio.on_exit_fill(e_fill)

        return entry_fills, exit_fills
