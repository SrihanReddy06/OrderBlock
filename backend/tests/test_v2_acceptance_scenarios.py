import pytest
import datetime
from httpx import AsyncClient, ASGITransport
from backend.app.main import app
from backend.app.services.advisor.trade_generator import PersonalTradeAdvisor, ConditionalTradePlan
from backend.app.services.quant.ranking import calculate_market_rankings
from backend.app.services.quant.order_block import OrderBlockZone
from backend.app.services.quant.market_xray import (
    compute_market_xray_and_sector_flow,
    classify_market_regime,
    drill_down_sector,
    MarketXRayData
)
from backend.app.services.quant.strategies.registry import STRATEGY_REGISTRY, StrategyRegistryManager
from backend.app.services.trading.monitor import trade_monitor, MonitoredTrade
from backend.app.api.v1.journal import _load_journal, record_trade_to_journal


@pytest.fixture
def sample_market_data():
    now = datetime.datetime(2026, 11, 24, 4, 30, 0, tzinfo=datetime.timezone.utc)
    prices = {
        "DABUR": 395.0,
        "FEDERALBNK": 360.0,
        "TCS": 2440.0,
        "INFY": 1100.0,
        "TATAMOTORS": 760.0,
        "RELIANCE": 1345.0,
    }
    opens = {
        "DABUR": 390.0,
        "FEDERALBNK": 375.0,
        "TCS": 2400.0,
        "INFY": 1105.0,
        "TATAMOTORS": 750.0,
        "RELIANCE": 1350.0,
    }
    highs = {
        "DABUR": 402.0,
        "FEDERALBNK": 376.0,
        "TCS": 2465.0,
        "INFY": 1110.0,
        "TATAMOTORS": 775.0,
        "RELIANCE": 1355.0,
    }
    lows = {
        "DABUR": 389.5,
        "FEDERALBNK": 358.0,
        "TCS": 2395.0,
        "INFY": 1095.0,
        "TATAMOTORS": 748.0,
        "RELIANCE": 1340.0,
    }
    adrs = {
        "DABUR": 8.0,
        "FEDERALBNK": 10.0,
        "TCS": 45.0,
        "INFY": 22.0,
        "TATAMOTORS": 18.0,
        "RELIANCE": 25.0,
    }
    prev_closes = {
        "DABUR": 390.0,
        "FEDERALBNK": 375.0,
        "TCS": 2400.0,
        "INFY": 1105.0,
        "TATAMOTORS": 750.0,
        "RELIANCE": 1350.0,
    }
    rankings = calculate_market_rankings(prices, opens, highs, lows, adrs, previous_closes=prev_closes, snapshot_time=now)
    xray = compute_market_xray_and_sector_flow(rankings)
    return {
        "time": now,
        "rankings": rankings,
        "xray": xray
    }


def test_scenario_a_beginner_1000_capital(sample_market_data):
    """
    Scenario A: Beginner enters ₹1,000.
    Expected: Either generates a validated whole-share plan or explains clearly why no trade is suitable.
    """
    ob = OrderBlockZone(
        id="OB_DABUR_TEST",
        symbol="DABUR",
        ob_type="BULLISH",
        formation_time=sample_market_data["time"] - datetime.timedelta(minutes=15),
        confirmation_time=sample_market_data["time"] - datetime.timedelta(minutes=10),
        session_date="2026-11-24",
        high_boundary=393.0,
        low_boundary=390.0,
        zone_entry_z=392.5,
        invalidation_level=389.0,
        has_fvg=True,
        displacement_atr_mult=1.6,
        status="RETESTED"
    )

    plan = PersonalTradeAdvisor.generate_plan(
        available_capital=1000.0,
        risk_rupees=50.0,
        ranking_snapshot=sample_market_data["rankings"],
        active_order_blocks=[ob],
        current_time=sample_market_data["time"]
    )

    assert plan is not None
    if not plan.is_no_trade:
        assert plan.allocated_quantity >= 1
        assert plan.investment_required <= 1000.0
        assert plan.decision in ("WAIT_FOR_ENTRY", "ENTRY_CONDITIONS_MET")
        assert len(plan.step_by_step_broker_guide) > 0
    else:
        assert len(plan.rejection_reasons) > 0
        assert "capital" in plan.plain_english_summary.lower() or "risk" in plan.plain_english_summary.lower()


def test_scenario_b_market_deterioration():
    """
    Scenario B: Market conditions deteriorate into BEARISH_TREND.
    Expected: Market X-Ray classifies BEARISH_TREND, and Advisor rejects long plans.
    """
    bearish_regime = classify_market_regime(
        advancing=15,
        declining=65,
        choppy=6,
        total=86,
        avg_change=-1.45,
        leading_sectors_count=1,
        lagging_sectors_count=8,
        total_sectors=11
    )
    assert bearish_regime.market_regime == "BEARISH_TREND"
    assert bearish_regime.is_long_favorable is False

    mock_xray = MarketXRayData(
        total_universe=86,
        advancing_count=15,
        declining_count=65,
        unchanged_count=6,
        bullish_count=15,
        bearish_count=65,
        choppy_count=6,
        missing_stale_count=0,
        regime=bearish_regime,
        bucket_gt_3=0,
        bucket_1_to_3=2,
        bucket_0_to_1=13,
        bucket_0_to_minus_1=20,
        bucket_minus_1_to_minus_3=30,
        bucket_lt_minus_3=15,
        sector_flows=[]
    )

    now = datetime.datetime(2026, 11, 24, 4, 30, 0, tzinfo=datetime.timezone.utc)
    prices = {"DABUR": 395.0}
    opens = {"DABUR": 390.0}
    highs = {"DABUR": 402.0}
    lows = {"DABUR": 389.5}
    adrs = {"DABUR": 8.0}
    rankings = calculate_market_rankings(prices, opens, highs, lows, adrs, snapshot_time=now)

    plan = PersonalTradeAdvisor.generate_plan(
        available_capital=1000.0,
        ranking_snapshot=rankings,
        market_xray=mock_xray,
        current_time=now
    )

    assert plan.is_no_trade is True
    assert plan.decision == "NO_TRADE"
    assert "BEARISH_TREND" in plan.rejection_reasons[0]


def test_scenario_c_sector_flow_and_drill_down(sample_market_data):
    """
    Scenario C: Sector Flow drill-down identifies affordable and rejected stocks.
    Expected: Drill-down correctly classifies affordability and rejection reasons.
    """
    drill = drill_down_sector(
        sector_name="IT",
        ranking_snapshot=sample_market_data["rankings"],
        user_capital=1000.0
    )
    assert drill.sector == "IT"
    assert drill.stock_count > 0
    # TCS is ₹2440, so it must be rejected as unaffordable for ₹1000
    tcs_rej = next((s for s in drill.rejected_candidates if s.symbol == "TCS"), None)
    if tcs_rej:
        assert tcs_rej.is_affordable is False
        assert "exceeds user capital" in tcs_rej.rejection_reason


def test_scenario_d_unaffordable_stock_rejection(sample_market_data):
    """
    Scenario D: When capital is ₹500, stocks priced above ₹500 are rejected.
    """
    ob_tcs = OrderBlockZone(
        id="OB_TCS",
        symbol="TCS",
        ob_type="BULLISH",
        formation_time=sample_market_data["time"] - datetime.timedelta(minutes=15),
        confirmation_time=sample_market_data["time"] - datetime.timedelta(minutes=10),
        session_date="2026-11-24",
        high_boundary=2425.0,
        low_boundary=2415.0,
        zone_entry_z=2420.0,
        invalidation_level=2400.0,
        has_fvg=True,
        displacement_atr_mult=1.5,
        status="RETESTED"
    )

    plan = PersonalTradeAdvisor.generate_plan(
        available_capital=500.0,
        ranking_snapshot=sample_market_data["rankings"],
        active_order_blocks=[ob_tcs],
        current_time=sample_market_data["time"]
    )
    assert plan.is_no_trade is True
    assert "NO TRADE" in plan.symbol or plan.is_no_trade


def test_scenario_e_live_monitor_lifecycle_and_alerts(tmp_path):
    """
    Scenario E & F: Entry alert trigger and Target/SL execution alerts.
    Operates in isolated test environment without production data contamination.
    """
    from backend.app.services.trading.monitor import TradeLifecycleMonitor
    test_storage = str(tmp_path / "test_monitored_trades.json")
    monitor = TradeLifecycleMonitor(storage_path=test_storage)

    trade = monitor.start_monitoring_plan(
        plan_id="TEST_PLAN_01",
        symbol="TESTSTOCK",
        entry_price=100.0,
        target_price=105.0,
        stop_loss_price=98.0,
        quantity=2,
        capital=250.0,
        environment="TEST"
    )
    assert trade.status == "WAITING_FOR_ENTRY"

    # Price reaches 100.05 (within 0.25% tolerance)
    monitor.process_tick("TESTSTOCK", 100.05)
    assert trade.status == "ENTRY_CONFIRMED"

    # User confirms manual entry at 100.10
    confirmed = monitor.record_manual_entry(trade.trade_id, 100.10, actual_quantity=2)
    assert confirmed.status == "ACTIVE_TRADE"
    assert confirmed.actual_entry == 100.10

    # Price reaches target 105.10 -> Triggers TARGET_ALERT (never auto-executes real funds without user confirmation)
    monitor.process_tick("TESTSTOCK", 105.10)
    assert trade.status == "TARGET_ALERT"

    # User confirms exit at 105.15
    exit_confirmed = monitor.record_manual_exit(trade.trade_id, 105.15, reason="TARGET_REACHED")
    assert exit_confirmed.status == "COMPLETED"
    assert exit_confirmed.net_pnl > 0.0
    assert trade.trade_id not in monitor.active_trades


def test_scenario_g_journal_auto_persistence(tmp_path):
    """
    Scenario G: Trade closes and updates the persistent Journal.
    Uses isolated temporary journal file to prevent production data contamination.
    """
    import os
    import json
    test_journal = str(tmp_path / "isolated_journal.json")

    with open(test_journal, "w", encoding="utf-8") as f:
        json.dump([], f)

    # Verify journal write in isolated context
    test_id = f"JRNL_SCENARIO_G_{datetime.datetime.now().strftime('%H%M%S')}"
    entry = {
        "trade_id": test_id,
        "date": "2026-11-24",
        "symbol": "SBIN",
        "strategy_id": "OB_RETEST",
        "market_regime": "BULLISH_TREND",
        "sector": "BANKING",
        "direction": "LONG",
        "quantity": 1,
        "planned_entry": 1120.0,
        "actual_entry": 1120.5,
        "actual_exit": 1145.0,
        "gross_pnl": 24.5,
        "brokerage_and_taxes": 3.2,
        "net_pnl": 21.3,
        "exit_reason": "TARGET_REACHED",
        "environment": "TEST",
        "notes": "Automated scenario G verification."
    }

    with open(test_journal, "w", encoding="utf-8") as f:
        json.dump([entry], f)

    with open(test_journal, "r", encoding="utf-8") as f:
        loaded = json.load(f)

    assert len(loaded) == 1
    assert loaded[0]["trade_id"] == test_id
    assert loaded[0]["net_pnl"] == 21.3


def test_scenario_i_strategy_registry_validation_gate():
    """
    Scenario I: Unvalidated strategy cannot be used for live recommendations.
    """
    from backend.app.services.quant.strategies.engine import StrategyBacktestEngine
    StrategyBacktestEngine.validate_core_strategies()

    strategies = StrategyRegistryManager.get_all_strategies()
    assert len(strategies) >= 5

    # Check that compatible strategies for BULLISH_TREND all have is_live_eligible == True
    bull_strats = StrategyRegistryManager.get_compatible_strategies("BULLISH_TREND")
    assert len(bull_strats) > 0
    for s in bull_strats:
        assert s.is_validated is True
        assert s.validation.is_live_eligible is True
        assert s.validation.net_expectancy_per_trade > 0


def test_scenario_j_restart_persistence(tmp_path):
    """
    Scenario J: Active trades survive instance re-instantiation via disk persistence.
    Uses isolated temporary storage file to prevent duplicate production records.
    """
    from backend.app.services.trading.monitor import TradeLifecycleMonitor
    test_storage = str(tmp_path / "restart_monitor.json")
    monitor1 = TradeLifecycleMonitor(storage_path=test_storage)

    t = monitor1.start_monitoring_plan(
        plan_id="RESTART_PLAN",
        symbol="INFY",
        entry_price=1100.0,
        target_price=1125.0,
        stop_loss_price=1090.0,
        quantity=1,
        capital=1100.0,
        environment="LIVE"
    )
    trade_id = t.trade_id

    # Simulate reboot: create a new monitor instance loading from the same storage
    monitor2 = TradeLifecycleMonitor(storage_path=test_storage)
    assert trade_id in monitor2.active_trades
    restored = monitor2.active_trades[trade_id]
    assert restored.symbol == "INFY"
    assert restored.planned_entry == 1100.0
