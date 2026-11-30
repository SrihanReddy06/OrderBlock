import datetime
import pytest
from backend.app.services.market_data.aggregator import Candle
from backend.app.services.quant.order_block import SmartMoneyStructureEngine


def test_order_block_detection_and_zero_lookahead():
    engine = SmartMoneyStructureEngine(symbol="RELIANCE")
    base_time = datetime.datetime(2026, 11, 24, 9, 15, 0)

    candles = []
    # Build synthetic 5m candles creating a swing high, then a dip, then a displacement breaking structure
    # Candle 0: 09:15 - [100, 103, 99, 102]
    candles.append(Candle(symbol="RELIANCE", timeframe="5m", timestamp=base_time, open=100.0, high=103.0, low=99.0, close=102.0, volume=1000, vwap=101.5))
    # Candle 1: 09:20 - [102, 106, 101, 105]
    candles.append(Candle(symbol="RELIANCE", timeframe="5m", timestamp=base_time + datetime.timedelta(minutes=5), open=102.0, high=106.0, low=101.0, close=105.0, volume=1200, vwap=103.5))
    # Candle 2: 09:25 - [105, 110, 104, 108] (Peak: Swing High candidate at index 2)
    candles.append(Candle(symbol="RELIANCE", timeframe="5m", timestamp=base_time + datetime.timedelta(minutes=10), open=105.0, high=110.0, low=104.0, close=108.0, volume=2000, vwap=107.0))
    # Candle 3: 09:30 - [108, 109, 105, 106] (Lower high)
    candles.append(Candle(symbol="RELIANCE", timeframe="5m", timestamp=base_time + datetime.timedelta(minutes=15), open=108.0, high=109.0, low=105.0, close=106.0, volume=1500, vwap=107.0))
    # Candle 4: 09:35 - [106, 107, 103, 104] (Down candle: originating OB candidate, completes swing high confirmation at idx 2)
    candles.append(Candle(symbol="RELIANCE", timeframe="5m", timestamp=base_time + datetime.timedelta(minutes=20), open=106.0, high=107.0, low=103.0, close=104.0, volume=1800, vwap=105.0))

    obs_step1 = engine.process_completed_candles(candles)
    # Swing high at idx 2 must now be confirmed!
    assert len(engine.swing_highs) == 1
    assert engine.swing_highs[0].bar_index == 2
    assert engine.swing_highs[0].price == 110.0
    # No BoS yet
    assert len(obs_step1) == 0

    # Candle 5: 09:40 - [104, 115, 104, 114] Strong Bullish Displacement breaking 110.0 swing high!
    candles.append(Candle(symbol="RELIANCE", timeframe="5m", timestamp=base_time + datetime.timedelta(minutes=25), open=104.0, high=115.0, low=104.0, close=114.0, volume=5000, vwap=110.0))
    obs_step2 = engine.process_completed_candles(candles)

    # Bullish Order Block must be formed from originating down-candle (index 4)
    assert len(obs_step2) == 1
    ob = obs_step2[0]
    assert ob.ob_type == "BULLISH"
    assert ob.high_boundary == 107.0
    assert ob.low_boundary == 103.0
    assert ob.zone_entry_z == 107.0
    assert ob.invalidation_level <= 103.0
    assert ob.status == "UNTESTED"

    # Candle 6: 09:45 - Retest into zone [103, 107]
    candles.append(Candle(symbol="RELIANCE", timeframe="5m", timestamp=base_time + datetime.timedelta(minutes=30), open=114.0, high=114.0, low=106.0, close=108.0, volume=2200, vwap=110.0))
    obs_step3 = engine.process_completed_candles(candles)
    assert ob.status == "RETESTED"
    assert ob.session_date == "2026-11-24"
    assert ob.first_retest_time is not None

    # Test Live Invalidation: If price drops below invalidation level (<= 102.90), zone is INVALIDATED
    active_live = engine.evaluate_live_price(current_price=101.50)
    assert ob.status == "INVALIDATED"
    assert ob.invalidation_time is not None
    assert len(active_live) == 0
