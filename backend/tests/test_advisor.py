import datetime
import pytest
from backend.app.services.advisor.capital_solver import CapitalSolver
from backend.app.services.advisor.trade_generator import PersonalTradeAdvisor
from backend.app.services.quant.ranking import calculate_market_rankings
from backend.app.services.quant.order_block import OrderBlockZone


def test_capital_solver_strict_risk_limit_450_entry():
    """
    Mandatory Audit Test:
    Capital: ₹1,000, Entry: ₹450, SL: ₹443, Risk: 1% (Risk Budget = ₹10.00).
    Price loss per share is ₹7.00.
    For Q=2, total loss exceeds ₹14 > ₹10.00.
    MUST NOT allocate Q=2!
    Must allocate Q=1 where total loss is <= ₹10.00.
    """
    res_1pct = CapitalSolver.solve(
        available_capital=1000.0,
        entry_price=450.0,
        target_price=470.0,
        stop_loss_price=443.0,
        risk_pct=1.0,  # ₹10 risk budget
        min_net_rr=1.5
    )
    assert res_1pct.is_eligible is True
    # MUST be strictly 1 share (Q=2 would violate the ₹10 risk budget!)
    assert res_1pct.allocated_quantity == 1
    assert res_1pct.estimated_sl_cost <= 10.00
    assert res_1pct.capital_required <= 1000.0


def test_capital_solver_2pct_risk_allows_2_shares():
    """
    With 2% risk (₹20 risk budget), Q=2 is permitted because ₹16.50 <= ₹20.00.
    """
    res_2pct = CapitalSolver.solve(
        available_capital=1000.0,
        entry_price=450.0,
        target_price=470.0,
        stop_loss_price=443.0,
        risk_pct=2.0,  # ₹20 risk budget
        min_net_rr=1.5
    )
    assert res_2pct.is_eligible is True
    assert res_2pct.allocated_quantity == 2
    assert res_2pct.estimated_sl_cost <= 20.00
    assert res_2pct.capital_required <= 1000.0


def test_capital_scaling_regression():
    # Capital: ₹500, ₹1000, ₹2000, ₹5000, ₹10000 on stock priced ₹250 (SL ₹245, Target ₹265)
    for cap in [500.0, 1000.0, 2000.0, 5000.0, 10000.0]:
        res = CapitalSolver.solve(
            available_capital=cap,
            entry_price=250.0,
            target_price=265.0,
            stop_loss_price=245.0,
            risk_pct=2.0,
            min_net_rr=1.5
        )
        assert res.is_eligible is True
        assert res.capital_required <= cap
        assert res.estimated_sl_cost <= (cap * 0.02)
        assert res.net_risk_reward >= 1.5


def test_capital_solver_insufficient_capital():
    # Capital: ₹1,000. Stock price: ₹1,850.
    res = CapitalSolver.solve(
        available_capital=1000.0,
        entry_price=1850.0,
        target_price=1900.0,
        stop_loss_price=1820.0
    )
    assert res.is_eligible is False
    assert res.allocated_quantity == 0
    assert "REASON_INSUFFICIENT_CAPITAL" in res.rejection_reason


def test_capital_solver_fee_erosion_rejection():
    # Gain of only ₹0.20 per share on 1 share priced at ₹100
    res = CapitalSolver.solve(
        available_capital=1000.0,
        entry_price=100.0,
        target_price=100.20,
        stop_loss_price=99.0
    )
    assert res.is_eligible is False
    assert "REASON_CHARGES_EXCEED_GAIN" in res.rejection_reason or "REASON_SUB_HURDLE_NET_RR" in res.rejection_reason


def test_trade_advisor_no_trade_when_market_closing():
    closing_time = datetime.datetime(2026, 11, 24, 9, 30, 0, tzinfo=datetime.timezone.utc)
    plan = PersonalTradeAdvisor.generate_plan(
        available_capital=1000.0,
        current_time=closing_time
    )
    assert plan.is_no_trade is True
    assert "REASON_SESSION_CLOSING" in plan.rejection_reasons[0]


def test_trade_advisor_end_to_end_plan():
    from backend.app.services.quant.strategies.registry import STRATEGY_REGISTRY, StrategyLifecycleStatus
    old_status = STRATEGY_REGISTRY["OB_RETEST"].lifecycle_status
    STRATEGY_REGISTRY["OB_RETEST"].lifecycle_status = StrategyLifecycleStatus.APPROVED
    try:
        mid_morning = datetime.datetime(2026, 11, 24, 5, 0, 0, tzinfo=datetime.timezone.utc)

        prices = {"TATAPOWER": 412.0}
        opens = {"TATAPOWER": 400.0}
        highs = {"TATAPOWER": 422.0}
        lows = {"TATAPOWER": 398.0}
        adrs = {"TATAPOWER": 10.0}

        rankings = calculate_market_rankings(prices, opens, highs, lows, adrs, snapshot_time=mid_morning)

        ob = OrderBlockZone(
            id="OB_TATAPOWER_TEST",
            symbol="TATAPOWER",
            ob_type="BULLISH",
            formation_time=mid_morning - datetime.timedelta(minutes=15),
            confirmation_time=mid_morning - datetime.timedelta(minutes=10),
            session_date="2026-11-24",
            high_boundary=408.0,
            low_boundary=404.0,
            zone_entry_z=408.0,
            invalidation_level=404.5,
            has_fvg=True,
            displacement_atr_mult=1.8,
            status="RETESTED"
        )

        plan = PersonalTradeAdvisor.generate_plan(
            available_capital=1000.0,
            risk_pct=3.0,
            min_net_rr=1.5,
            ranking_snapshot=rankings,
            active_order_blocks=[ob],
            current_time=mid_morning
        )

        assert plan.is_no_trade is False
        assert plan.symbol == "TATAPOWER"
        assert plan.investment_required <= 1000.0
        assert plan.allocated_quantity >= 1
        assert plan.net_risk_reward >= 1.5
        assert len(plan.entry_confirmation_conditions) > 0
        assert len(plan.reasons_for_selection) > 0
    finally:
        STRATEGY_REGISTRY["OB_RETEST"].lifecycle_status = old_status
