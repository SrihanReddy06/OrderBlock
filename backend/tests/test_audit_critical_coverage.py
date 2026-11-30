import pytest
import datetime
from backend.app.services.advisor.fee_engine import (
    GrowwFeeEngine, get_broker_config, FeeConfig, OrderLegCharges, CompleteFeeBreakdown, BROKER_CONFIGS
)
from backend.app.services.advisor.capital_solver import CapitalSolver
from backend.app.services.quant.backtesting.portfolio import PortfolioManager, ActivePosition
from backend.app.services.quant.backtesting.risk import RiskManager
from backend.app.services.quant.backtesting.execution import ExecutionSimulator
from backend.app.services.quant.backtesting.events import (
    MarketEvent, SignalEvent, OrderEvent, FillEvent, OrderType, OrderDirection
)
from backend.app.services.quant.backtesting.engine import EventDrivenBacktester


def test_fee_engine_all_edge_cases_and_brokers():
    # 1. Zero quantity or price
    zero_leg = GrowwFeeEngine.calculate_leg_charges(0, 100.0, is_buy=True)
    assert zero_leg.turnover == 0.0
    assert zero_leg.total_charges == 0.0

    zero_breakdown = GrowwFeeEngine.calculate_charges(0, 100.0, 105.0)
    assert zero_breakdown.total_turnover == 0.0
    assert zero_breakdown.total_charges == 0.0

    # Zero quantity break even
    be_zero = GrowwFeeEngine.calculate_break_even_price(0, 100.0)
    assert be_zero == 100.0

    # 2. Test each broker config
    for b_name in ["GROWW", "ZERODHA", "UPSTOX", "DHAN", "UNKNOWN_BROKER"]:
        cfg = get_broker_config(b_name)
        assert cfg is not None
        charges = GrowwFeeEngine.calculate_charges(10, 500.0, 505.0, config=cfg)
        assert charges.total_charges > 0

    # 3. Large price break even loop test
    be_high = GrowwFeeEngine.calculate_break_even_price(1, 100.0, tick_size=0.01)
    assert be_high > 100.0


def test_capital_solver_boundary_conditions():
    # Zero capital
    res1 = CapitalSolver.solve(0.0, 100.0, 105.0, 95.0)
    assert not res1.is_eligible
    assert "REASON_INVALID_CAPITAL" in res1.rejection_reason

    # Zero entry price
    res2 = CapitalSolver.solve(1000.0, 0.0, 105.0, 95.0)
    assert not res2.is_eligible
    assert "REASON_INVALID_CAPITAL" in res2.rejection_reason

    # Invalid stop loss >= entry
    res3 = CapitalSolver.solve(1000.0, 100.0, 105.0, 100.0)
    assert not res3.is_eligible
    assert "REASON_INVALID_STRUCTURE" in res3.rejection_reason

    # Invalid target <= entry
    res4 = CapitalSolver.solve(1000.0, 100.0, 100.0, 95.0)
    assert not res4.is_eligible
    assert "REASON_INVALID_TARGET" in res4.rejection_reason


def test_risk_manager_zero_buying_power():
    portfolio = PortfolioManager(initial_capital=100.0)
    portfolio.cash = 0.0  # Exhausted cash
    risk_mgr = RiskManager()
    sig = SignalEvent(
        timestamp=datetime.datetime(2024, 1, 1, 10, 0),
        symbol="SBIN",
        strategy_id="OB_RETEST",
        target_price=510.0,
        stop_loss_price=490.0,
        zone_entry_price=500.0,
        signal_bar_idx=1
    )
    order = risk_mgr.evaluate_signal(sig, portfolio, current_market_price=500.0)
    assert order is None


def test_portfolio_manager_edge_cases():
    pm = PortfolioManager(initial_capital=1000.0)
    # Entry fill with cost greater than available cash
    fill = FillEvent(
        timestamp=datetime.datetime(2024, 1, 1, 10, 0),
        fill_id="F1",
        order_id="O1",
        trade_id="T1",
        symbol="RELIANCE",
        strategy_id="OB_RETEST",
        direction=OrderDirection.BUY,
        quantity=10,
        fill_price=2500.0,
        commission=20.0,
        statutory_taxes=10.0,
        slippage=5.0,
        total_charges=30.0
    )
    # total trade cost is ~25030 > 1000 cash
    assert not pm.on_entry_fill(fill, target_price=2600.0, stop_loss_price=2400.0)

    # Exit fill on non-existent position
    exit_fill = FillEvent(
        timestamp=datetime.datetime(2024, 1, 1, 10, 30),
        fill_id="F2",
        order_id="O2",
        trade_id="NON_EXISTENT",
        symbol="RELIANCE",
        strategy_id="OB_RETEST",
        direction=OrderDirection.SELL,
        quantity=1,
        fill_price=2550.0,
        commission=20.0,
        statutory_taxes=10.0,
        slippage=5.0,
        total_charges=30.0
    )
    assert pm.on_exit_fill(exit_fill) is None


def test_execution_simulator_diagnostic_modes():
    pm = PortfolioManager(initial_capital=100000.0)
    ts = datetime.datetime(2024, 1, 1, 10, 0)

    # 1. Zero cost simulator
    sim_zero = ExecutionSimulator(zero_cost_mode=True, tick_size=0.05)
    assert sim_zero._get_effective_tick_size("INFY") == 0.05
    ord1 = OrderEvent(
        timestamp=ts,
        order_id="ORD_1",
        trade_id="TRD_1",
        symbol="INFY",
        strategy_id="OB_RETEST",
        order_type=OrderType.MARKET,
        direction=OrderDirection.BUY,
        quantity=10,
        target_price=1550.0,
        stop_loss_price=1480.0
    )
    sim_zero.submit_order(ord1)

    mkt1 = MarketEvent(
        timestamp=ts,
        symbol="INFY",
        open=1500.0,
        high=1510.0,
        low=1495.0,
        close=1505.0,
        volume=10000,
        vwap=1502.0,
        bar_index=1,
        datetime_ist="2024-01-01 10:00:00"
    )
    entries, exits = sim_zero.process_market_event(mkt1, pm)
    assert len(entries) == 1
    assert entries[0].commission == 0.0
    assert entries[0].slippage == 0.0

    # 2. Target hit exit
    mkt_target = MarketEvent(
        timestamp=datetime.datetime(2024, 1, 1, 10, 5),
        symbol="INFY",
        open=1520.0,
        high=1560.0,
        low=1515.0,
        close=1555.0,
        volume=10000,
        vwap=1530.0,
        bar_index=2,
        datetime_ist="2024-01-01 10:05:00"
    )
    entries, exits = sim_zero.process_market_event(mkt_target, pm)
    assert len(exits) == 1
    assert exits[0].exit_reason == "TARGET_HIT"
    assert exits[0].fill_price == 1550.0

    # 3. Stop loss and Slippage-only mode
    pm2 = PortfolioManager(initial_capital=50000.0)
    sim_slip = ExecutionSimulator(slippage_only_mode=True, tick_size=0.05)
    ord2 = OrderEvent(
        timestamp=ts,
        order_id="ORD_2",
        trade_id="TRD_2",
        symbol="TATASTEEL",
        strategy_id="OB_RETEST",
        order_type=OrderType.MARKET,
        direction=OrderDirection.BUY,
        quantity=20,
        target_price=150.0,
        stop_loss_price=135.0
    )
    sim_slip.submit_order(ord2)
    # micro stock < 200
    mkt2 = MarketEvent(
        timestamp=ts,
        symbol="TATASTEEL",
        open=140.0,
        high=142.0,
        low=139.0,
        close=141.0,
        volume=5000,
        vwap=140.5,
        bar_index=1,
        datetime_ist="2024-01-01 10:00:00"
    )
    sim_slip.process_market_event(mkt2, pm2)
    assert "TRD_2" in pm2.open_positions

    # Trigger stop loss
    mkt_sl = MarketEvent(
        timestamp=datetime.datetime(2024, 1, 1, 10, 5),
        symbol="TATASTEEL",
        open=136.0,
        high=137.0,
        low=134.0,
        close=134.5,
        volume=5000,
        vwap=135.0,
        bar_index=2,
        datetime_ist="2024-01-01 10:05:00"
    )
    _, exits2 = sim_slip.process_market_event(mkt_sl, pm2)
    assert len(exits2) == 1
    assert exits2[0].exit_reason == "STOP_LOSS_HIT"
    assert exits2[0].commission == 0.0
    assert exits2[0].slippage > 0.0

    # 4. Brokerage only mode & Spread only mode & cost multiplier
    sim_brok = ExecutionSimulator(brokerage_only_mode=True, cost_multiplier=1.5)
    sim_spread = ExecutionSimulator(spread_only_mode=True)
    assert sim_brok.brokerage_only_mode
    assert sim_spread.spread_only_mode
