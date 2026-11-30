import pytest
from backend.app.services.advisor.fee_engine import GrowwFeeEngine, DEFAULT_FEE_CONFIG


def test_groww_fee_breakdown_official_example():
    # Buy 100 shares @ ₹500, Sell @ ₹510
    # Buy Turnover: ₹50,000, Sell Turnover: ₹51,000, Total Turnover: ₹101,000
    res = GrowwFeeEngine.calculate_charges(quantity=100, buy_price=500.0, sell_price=510.0)

    # 1. Brokerage: 0.1% of ₹50,000 is ₹50, capped at ₹20 per leg -> ₹20 buy, ₹20 sell -> ₹40 total
    assert res.buy_leg.brokerage == 20.00
    assert res.exit_leg.brokerage == 20.00
    assert res.total_brokerage == 40.00

    # 2. STT: 0.025% of ₹51,000 sell turnover -> ₹12.75 (0 on buy leg)
    assert res.buy_leg.stt == 0.0
    assert res.exit_leg.stt == 12.75
    assert res.total_stt == 12.75

    # 3. Exchange charges (NSE 0.00297%): Buy: ₹1.49, Sell: ₹1.51 -> Total: ₹3.00
    assert res.total_exchange_charges == 3.00

    # 4. Stamp duty (0.003% on buy only): ₹1.50
    assert res.buy_leg.stamp_duty == 1.50
    assert res.exit_leg.stamp_duty == 0.0

    # 5. SEBI turnover (0.0001%): ₹0.10
    assert res.total_sebi_charges == 0.10

    # 6. IPFT charges (0.0001%): ₹0.10
    assert res.total_ipft_charges == 0.10

    # 7. GST: 18% of (40 + 3.00 + 0.10 + 0.10) = 18% of 43.20 = ₹7.78
    assert res.total_gst == 7.78

    # Total charges: 40 + 12.75 + 3.00 + 1.50 + 0.10 + 0.10 + 7.78 = ₹65.23
    assert res.total_charges == 65.23

    # Gross PnL: ₹1,000.00 -> Net PnL: ₹934.77
    assert res.net_pnl == 934.77

    # Break-even price must round up to nearest ₹0.05
    assert res.break_even_price >= 500.65
    assert round(res.break_even_price % 0.05, 2) in (0.0, 0.05)


def test_groww_small_order_brokerage_rate():
    # Buy 1 share @ ₹100, Sell @ ₹105 (Turnover: ₹100 buy, ₹105 sell)
    # Groww official equity intraday is 0.05% or ₹20 whichever is lower (no min floor)
    # 0.05% of ₹100 = ₹0.05, 0.05% of ₹105 = 0.0525 (rounds to 0.05)
    res = GrowwFeeEngine.calculate_charges(quantity=1, buy_price=100.0, sell_price=105.0)
    assert res.buy_leg.brokerage == 0.05
    assert res.exit_leg.brokerage == 0.05
    assert res.total_brokerage == 0.10


def test_groww_separate_entry_and_exit_charges():
    res = GrowwFeeEngine.calculate_charges(quantity=10, buy_price=200.0, sell_price=210.0)
    assert res.buy_leg.total_charges > 0.0
    assert res.exit_leg.total_charges > 0.0
    assert res.total_charges == round(res.buy_leg.total_charges + res.exit_leg.total_charges, 2)
