import pytest
import datetime
from backend.app.services.quant.backtesting.events import (
    MarketEvent, SignalEvent, OrderEvent, FillEvent, OrderType, OrderDirection
)
from backend.app.services.quant.backtesting.portfolio import PortfolioManager
from backend.app.services.quant.backtesting.risk import RiskManager
from backend.app.services.quant.backtesting.execution import ExecutionSimulator
from backend.app.services.quant.backtesting.engine import EventDrivenBacktester


def test_portfolio_manager_cash_accounting_and_no_concurrent_reuse():
    """
    PORTFOLIO ACCOUNTING INVARIANT:
    Multiple trades cannot independently reuse the same cash.
    Reserved capital must be locked until position is closed.
    """
    portfolio = PortfolioManager(initial_capital=1000.0)
    assert portfolio.cash == 1000.0
    assert portfolio.available_buying_power == 1000.0

    now = datetime.datetime(2026, 11, 24, 10, 0, 0)

    # Fill 1: Buy 2 shares of TATAPOWER @ 340.0 (Cost = 680 + 2.50 charges = 682.50)
    fill1 = FillEvent(
        timestamp=now,
        fill_id="F1",
        order_id="O1",
        trade_id="T1",
        symbol="TATAPOWER",
        strategy_id="OB_RETEST",
        direction=OrderDirection.BUY,
        quantity=2,
        fill_price=340.0,
        commission=1.50,
        statutory_taxes=1.00,
        slippage=0.20,
        total_charges=2.50
    )
    ok1 = portfolio.on_entry_fill(fill1, target_price=348.0, stop_loss_price=336.0)
    assert ok1 is True
    assert portfolio.cash == 317.50
    assert portfolio.available_buying_power == 317.50

    # Fill 2: Try to buy 2 shares of HDFCBANK @ 850.0 (Cost = 1700.0) -> MUST BE REJECTED!
    fill2 = FillEvent(
        timestamp=now,
        fill_id="F2",
        order_id="O2",
        trade_id="T2",
        symbol="HDFCBANK",
        strategy_id="OB_RETEST",
        direction=OrderDirection.BUY,
        quantity=2,
        fill_price=850.0,
        commission=2.00,
        statutory_taxes=1.50,
        slippage=0.20,
        total_charges=3.50
    )
    ok2 = portfolio.on_entry_fill(fill2, target_price=870.0, stop_loss_price=840.0)
    assert ok2 is False, "Portfolio allowed unbacked buying power!"
    assert len(portfolio.open_positions) == 1

    # Exit Fill 1 at target 348.0 (Gross = 696.0 - charges 2.50 = 693.50)
    exit1 = FillEvent(
        timestamp=now + datetime.timedelta(minutes=15),
        fill_id="E1",
        order_id="OE1",
        trade_id="T1",
        symbol="TATAPOWER",
        strategy_id="OB_RETEST",
        direction=OrderDirection.SELL,
        quantity=2,
        fill_price=348.0,
        commission=1.50,
        statutory_taxes=1.00,
        slippage=0.0,
        total_charges=2.50,
        exit_reason="TARGET_HIT"
    )
    trade_rec = portfolio.on_exit_fill(exit1)
    assert trade_rec is not None
    assert trade_rec["gross_pnl"] == 16.0
    assert trade_rec["net_pnl"] == 11.0  # 16.0 - 5.0 total charges
    assert portfolio.cash == 1011.0
    assert len(portfolio.open_positions) == 0


def test_execution_simulator_conservative_conflict_resolution():
    """
    CONSERVATIVE DUAL-TOUCH RESOLUTION:
    If a candle touches both target and stop loss, SL is assumed hit first!
    """
    portfolio = PortfolioManager(initial_capital=1000.0)
    now = datetime.datetime(2026, 11, 24, 10, 0, 0)

    # Open position with Target = 350.0, SL = 335.0
    fill = FillEvent(
        timestamp=now,
        fill_id="F1",
        order_id="O1",
        trade_id="T1",
        symbol="TATAPOWER",
        strategy_id="OB_RETEST",
        direction=OrderDirection.BUY,
        quantity=1,
        fill_price=340.0,
        commission=1.0,
        statutory_taxes=0.5,
        slippage=0.1,
        total_charges=1.5
    )
    portfolio.on_entry_fill(fill, target_price=350.0, stop_loss_price=335.0)

    sim = ExecutionSimulator()

    # Candle with extreme wick touching BOTH: High = 355.0 (TP), Low = 330.0 (SL)
    conflict_bar = MarketEvent(
        timestamp=now + datetime.timedelta(minutes=5),
        symbol="TATAPOWER",
        open=340.0,
        high=355.0,
        low=330.0,
        close=345.0,
        volume=10000,
        vwap=340.0,
        bar_index=5,
        is_session_open=False,
        is_session_close=False,
        datetime_ist="2026-11-24 10:05:00"
    )

    _, exit_fills = sim.process_market_event(conflict_bar, portfolio)
    assert len(exit_fills) == 1
    assert exit_fills[0].exit_reason == "CONSERVATIVE_CONFLICT_SL", (
        f"Expected CONSERVATIVE_CONFLICT_SL, got {exit_fills[0].exit_reason}"
    )


def test_risk_manager_strict_budget_enforcement():
    """
    RISK ENFORCEMENT:
    RiskManager must enforce exact user risk percentage and never artificially inflate budget.
    """
    portfolio = PortfolioManager(initial_capital=1000.0)
    risk_mgr = RiskManager(risk_pct=1.0, min_net_rr=1.50)  # 1% of 1000 is ₹10.0 risk

    now = datetime.datetime(2026, 11, 24, 10, 0, 0)
    # Signal with SL distance = 15.0 per share (1 share loss = ₹15 + fees > ₹10 budget)
    sig = SignalEvent(
        timestamp=now,
        symbol="TATAPOWER",
        strategy_id="OB_RETEST",
        direction="LONG",
        target_price=375.0,
        stop_loss_price=325.0,  # 340 - 325 = 15 risk
        zone_entry_price=340.0,
        signal_bar_idx=3
    )

    order = risk_mgr.evaluate_signal(sig, portfolio, current_market_price=340.0)
    assert order is None, "Risk manager allowed order exceeding 1% risk budget!"
