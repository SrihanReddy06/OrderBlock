import datetime
import pytest
from backend.app.services.market_data.universe import universe_manager
from backend.app.services.market_data.aggregator import CandleAggregator, Tick
from backend.app.services.market_data.replay import MarketSimulationEngine


def test_universe_manager_loading():
    symbols = universe_manager.get_all_symbols()
    assert len(symbols) >= 50
    assert "HDFCBANK" in symbols
    assert "TCS" in symbols
    assert "RELIANCE" in symbols

    meta = universe_manager.get_meta("HDFCBANK")
    assert meta is not None
    assert meta.sector == "BANKING"
    assert meta.tick_size == 0.05
    assert meta.base_price > 500.0
    assert universe_manager.get_meta("TCS").base_price > 1000.0


def test_candle_aggregator_1m_and_5m():
    agg = CandleAggregator(symbol="HDFCBANK")
    base_time = datetime.datetime(2026, 11, 24, 9, 15, 0)

    # Tick 1: 09:15:10
    t1 = Tick(symbol="HDFCBANK", timestamp=base_time + datetime.timedelta(seconds=10), ltp=1700.0, volume=100)
    res1 = agg.process_tick(t1)
    assert res1["completed_1m"] is None
    assert res1["completed_5m"] is None
    assert agg.current_1m.high == 1700.0
    assert agg.current_1m.low == 1700.0
    assert agg.current_1m.volume == 100

    # Tick 2: 09:15:30 with higher price
    t2 = Tick(symbol="HDFCBANK", timestamp=base_time + datetime.timedelta(seconds=30), ltp=1705.0, volume=200)
    agg.process_tick(t2)
    assert agg.current_1m.high == 1705.0
    assert agg.current_1m.volume == 300

    # Tick 3: 09:16:05 (completes first 1m bar)
    t3 = Tick(symbol="HDFCBANK", timestamp=base_time + datetime.timedelta(minutes=1, seconds=5), ltp=1703.0, volume=150)
    res3 = agg.process_tick(t3)
    assert res3["completed_1m"] is not None
    assert res3["completed_1m"].close == 1705.0
    assert res3["completed_1m"].open == 1700.0
    assert res3["completed_1m"].high == 1705.0
    assert res3["completed_1m"].low == 1700.0
    assert res3["completed_5m"] is None

    # Ticks spanning past 09:20:00 (completes first 5m bar)
    t4 = Tick(symbol="HDFCBANK", timestamp=base_time + datetime.timedelta(minutes=5, seconds=2), ltp=1710.0, volume=50)
    res4 = agg.process_tick(t4)
    assert res4["completed_5m"] is not None
    assert res4["completed_5m"].timeframe == "5m"
    assert res4["completed_5m"].open == 1700.0


def test_market_simulation_engine_deterministic():
    engine = MarketSimulationEngine()
    symbols = list(engine.aggregators.keys())
    assert len(symbols) >= 50

    # Advance 1 minute
    snapshot = engine.generate_next_minute_snapshot()
    assert len(snapshot) == len(symbols)
    assert "HDFCBANK" in snapshot
    assert snapshot["HDFCBANK"].ltp > 0.0

    # Check high and low tracking
    assert engine.session_highs["HDFCBANK"] >= engine.session_opens["HDFCBANK"] or engine.session_highs["HDFCBANK"] >= snapshot["HDFCBANK"].ltp
