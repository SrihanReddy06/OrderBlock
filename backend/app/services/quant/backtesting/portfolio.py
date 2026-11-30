import datetime
from typing import Dict, List, Optional
from pydantic import BaseModel, Field
from backend.app.services.quant.backtesting.events import FillEvent, OrderDirection


class ActivePosition(BaseModel):
    trade_id: str
    symbol: str
    strategy_id: str
    direction: str = "LONG"
    quantity: int
    entry_price: float
    entry_time: str
    target_price: float
    stop_loss_price: float
    current_price: float
    entry_charges: float
    entry_slippage: float
    market_regime: str = "UNKNOWN"
    is_out_of_sample: bool = False
    holding_bars: int = 0
    mfe: float = 0.0
    mae: float = 0.0
    planned_entry: float = 0.0
    signal_time: str = ""
    rvol: float = 1.0
    volatility_atr: float = 0.0


class PortfolioManager:
    """
    Portfolio Manager enforcing strict multi-asset capital accounting:
    - Total Equity = Cash + Unrealized P&L of open positions
    - Reserved Capital = Capital committed to open positions
    - Available Buying Power = max(0, Cash - Reserved Capital)
    - Prevents independent reuse of capital across concurrent positions
    - Maintains chronological mark-to-market equity curve and drawdown
    """

    def __init__(self, initial_capital: float = 1000.0):
        self.initial_capital = round(initial_capital, 2)
        self.cash = round(initial_capital, 2)
        self.reserved_capital = 0.0
        self.open_positions: Dict[str, ActivePosition] = {}
        self.closed_trades: List[Dict] = []
        self.equity_curve: List[Dict] = []
        self.peak_equity = self.initial_capital
        self.max_drawdown_pct = 0.0
        self.max_drawdown_rupees = 0.0
        self.total_brokerage = 0.0
        self.total_taxes = 0.0
        self.total_slippage = 0.0

    @property
    def available_buying_power(self) -> float:
        return max(0.0, round(self.cash, 2))

    def can_allocate(self, required_capital: float) -> bool:
        """Strictly verifies if unallocated cash can support the trade"""
        return self.available_buying_power >= required_capital

    def on_entry_fill(self, fill: FillEvent, target_price: float, stop_loss_price: float) -> bool:
        """Executes position opening and locks cash"""
        total_trade_cost = round((fill.quantity * fill.fill_price) + fill.total_charges, 2)
        if total_trade_cost > self.cash:
            return False  # Capital breached

        self.cash = round(self.cash - total_trade_cost, 2)
        self.reserved_capital = round(self.reserved_capital + (fill.quantity * fill.fill_price), 2)
        self.total_brokerage = round(self.total_brokerage + fill.commission, 2)
        self.total_taxes = round(self.total_taxes + fill.statutory_taxes, 2)
        self.total_slippage = round(self.total_slippage + fill.slippage, 2)

        pos = ActivePosition(
            trade_id=fill.trade_id,
            symbol=fill.symbol,
            strategy_id=fill.strategy_id,
            direction="LONG",
            quantity=fill.quantity,
            entry_price=fill.fill_price,
            entry_time=fill.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            target_price=target_price,
            stop_loss_price=stop_loss_price,
            current_price=fill.fill_price,
            entry_charges=fill.total_charges,
            entry_slippage=fill.slippage,
            market_regime=fill.market_regime,
            is_out_of_sample=fill.is_out_of_sample,
            holding_bars=0,
            planned_entry=fill.fill_price - (fill.slippage / max(1, fill.quantity)),
            signal_time=fill.timestamp.strftime("%Y-%m-%d %H:%M:%S")
        )
        self.open_positions[fill.trade_id] = pos
        return True

    def on_exit_fill(self, fill: FillEvent) -> Optional[Dict]:
        """Closes position, computes net P&L, and returns funds to cash"""
        pos = self.open_positions.pop(fill.trade_id, None)
        if not pos:
            return None

        gross_exit_value = round(fill.quantity * fill.fill_price, 2)
        gross_pnl = round((fill.fill_price - pos.entry_price) * pos.quantity, 2)
        tot_charges = round(pos.entry_charges + fill.total_charges, 2)
        tot_slip = round(pos.entry_slippage + fill.slippage, 2)
        net_pnl = round(gross_pnl - tot_charges, 2)

        # Release reserved capital and credit proceeds minus exit charges to cash
        self.cash = round(self.cash + gross_exit_value - fill.total_charges, 2)
        self.reserved_capital = max(0.0, round(self.reserved_capital - (pos.quantity * pos.entry_price), 2))
        self.total_brokerage = round(self.total_brokerage + fill.commission, 2)
        self.total_taxes = round(self.total_taxes + fill.statutory_taxes, 2)
        self.total_slippage = round(self.total_slippage + fill.slippage, 2)

        stop_dist = round(abs(pos.entry_price - pos.stop_loss_price), 2)
        target_dist = round(abs(pos.target_price - pos.entry_price), 2)

        trade_rec = {
            "trade_id": pos.trade_id,
            "session_date": pos.entry_time[:10],
            "symbol": pos.symbol,
            "strategy_id": pos.strategy_id,
            "direction": pos.direction,
            "quantity": pos.quantity,
            "signal_time": pos.signal_time,
            "entry_time": pos.entry_time,
            "expected_entry": round(pos.planned_entry, 2),
            "entry_price": pos.entry_price,
            "target_price": pos.target_price,
            "stop_loss_price": pos.stop_loss_price,
            "stop_loss_distance": stop_dist,
            "target_distance": target_dist,
            "exit_time": fill.timestamp.strftime("%Y-%m-%d %H:%M:%S"),
            "exit_price": fill.fill_price,
            "exit_reason": fill.exit_reason,
            "holding_bars": pos.holding_bars,
            "holding_duration_mins": pos.holding_bars * 5,
            "mfe": round(pos.mfe, 2),
            "mae": round(pos.mae, 2),
            "mfe_pct": round((pos.mfe / max(1.0, pos.entry_price)) * 100.0, 2),
            "mae_pct": round((pos.mae / max(1.0, pos.entry_price)) * 100.0, 2),
            "gross_pnl": gross_pnl,
            "brokerage": round(pos.entry_charges * 0.5 + fill.commission, 2),
            "statutory_taxes": round(tot_charges - (pos.entry_charges * 0.5 + fill.commission), 2),
            "slippage_cost": tot_slip,
            "net_pnl": net_pnl,
            "market_regime": pos.market_regime,
            "is_out_of_sample": pos.is_out_of_sample
        }
        self.closed_trades.append(trade_rec)
        return trade_rec

    def update_mark_to_market(self, timestamp: datetime.datetime, current_prices: Dict[str, float], record_curve: bool = True):
        """Calculates current portfolio equity, exposure, and peak-to-trough drawdown"""
        unrealized_pnl = 0.0
        holdings_value = 0.0

        if self.open_positions:
            for pos in self.open_positions.values():
                curr_p = current_prices.get(pos.symbol, pos.entry_price)
                pos.current_price = curr_p
                unrealized_pnl += (curr_p - pos.entry_price) * pos.quantity
                holdings_value += (curr_p * pos.quantity)

        total_equity = round(self.cash + holdings_value, 2)
        if total_equity > self.peak_equity:
            self.peak_equity = total_equity

        dd_rupees = round(self.peak_equity - total_equity, 2)
        dd_pct = round((dd_rupees / max(1.0, self.peak_equity)) * 100.0, 2) if self.peak_equity > 0 else 0.0

        if dd_pct > self.max_drawdown_pct:
            self.max_drawdown_pct = dd_pct
            self.max_drawdown_rupees = dd_rupees

        if record_curve:
            exposure_pct = round((holdings_value / max(1.0, total_equity)) * 100.0, 2)
            ts_str = timestamp.strftime("%Y-%m-%d %H:%M:%S") if isinstance(timestamp, datetime.datetime) else str(timestamp)
            self.equity_curve.append({
                "timestamp": ts_str,
                "cash": self.cash,
                "holdings_value": round(holdings_value, 2),
                "total_equity": total_equity,
                "unrealized_pnl": round(unrealized_pnl, 2),
                "drawdown_pct": dd_pct,
                "exposure_pct": exposure_pct
            })
