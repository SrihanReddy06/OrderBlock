import datetime
import pytest
from backend.app.services.quant.excursion import compute_directional_excursion
from backend.app.services.quant.ranking import calculate_market_rankings


def test_asymmetry_2_to_1_rule():
    # Case A: Bullish dominance (5.0 > 2 * 2.0)
    res_bull = compute_directional_excursion(
        symbol="TEST",
        open_price=100.0,
        high_price=105.0,
        low_price=98.0,
        current_price=104.0,
        frozen_adr=4.0
    )
    assert res_bull.dominant_direction == "BULLISH"
    assert res_bull.max_excursion_up == 5.0
    assert res_bull.max_excursion_down == 2.0
    assert res_bull.asymmetry_ratio == 2.5
    assert res_bull.normalized_strength == 1.25

    # Case B: Choppy (5.0 <= 2 * 3.0)
    res_chop = compute_directional_excursion(
        symbol="TEST",
        open_price=100.0,
        high_price=105.0,
        low_price=97.0,
        current_price=101.0,
        frozen_adr=4.0
    )
    assert res_chop.dominant_direction == "CHOPPY"
    assert res_chop.normalized_strength == 0.0

    # Case C: Bearish dominance (7.0 > 2 * 2.0)
    res_bear = compute_directional_excursion(
        symbol="TEST",
        open_price=100.0,
        high_price=102.0,
        low_price=93.0,
        current_price=94.0,
        frozen_adr=4.0
    )
    assert res_bear.dominant_direction == "BEARISH"
    assert res_bear.max_excursion_down == 7.0
    assert res_bear.asymmetry_ratio == 3.5
    assert res_bear.normalized_strength == 1.75


def test_ranking_and_sector_diversification():
    prices = {
        "HDFCBANK": 1750.0,  # Sector: BANKING
        "ICICIBANK": 1300.0,  # Sector: BANKING
        "TCS": 4200.0,        # Sector: IT
        "RELIANCE": 1320.0,   # Sector: ENERGY
        "TATAMOTORS": 750.0,  # Sector: AUTO
    }
    opens = {
        "HDFCBANK": 1700.0,
        "ICICIBANK": 1250.0,
        "TCS": 4100.0,
        "RELIANCE": 1280.0,
        "TATAMOTORS": 800.0,
    }
    highs = {
        "HDFCBANK": 1755.0,
        "ICICIBANK": 1305.0,
        "TCS": 4210.0,
        "RELIANCE": 1325.0,
        "TATAMOTORS": 802.0,
    }
    lows = {
        "HDFCBANK": 1695.0,
        "ICICIBANK": 1248.0,
        "TCS": 4095.0,
        "RELIANCE": 1278.0,
        "TATAMOTORS": 745.0,
    }
    adrs = {
        "HDFCBANK": 25.0,
        "ICICIBANK": 20.0,
        "TCS": 60.0,
        "RELIANCE": 20.0,
        "TATAMOTORS": 20.0,
    }

    snapshot = calculate_market_rankings(prices, opens, highs, lows, adrs)
    assert snapshot.total_universe_count >= 50
    assert len(snapshot.bullish_top_20) > 0
    assert len(snapshot.bullish_picks) <= 3

    # Verify sector diversification in Bullish Picks: no duplicate sectors
    selected_sectors = [p.sector for p in snapshot.bullish_picks]
    assert len(selected_sectors) == len(set(selected_sectors))
