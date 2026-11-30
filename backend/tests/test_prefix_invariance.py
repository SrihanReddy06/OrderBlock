import pytest
import datetime
from backend.app.services.quant.backtesting.events import MarketEvent
from backend.app.services.quant.strategies.order_block_retest import OrderBlockRetestStrategy
from backend.app.services.quant.strategies.opening_range_breakout import OpeningRangeBreakoutStrategy
from backend.app.services.quant.strategies.vwap_pullback import VWAPPullbackStrategy
from backend.app.services.quant.strategies.momentum_continuation import MomentumContinuationStrategy


def generate_synthetic_stream(count: int = 40) -> list[MarketEvent]:
    events = []
    base_time = datetime.datetime(2026, 11, 24, 9, 15, 0)
    price = 500.0
    for i in range(count):
        # Deterministic price oscillation
        high = price + 2.0
        low = price - 1.0
        close = price + 1.0
        vol = 5000 + (i * 200)
        dt = base_time + datetime.timedelta(minutes=i * 5)
        dt_str = dt.strftime("%Y-%m-%d %H:%M:%S")

        events.append(MarketEvent(
            timestamp=dt,
            symbol="TATAPOWER",
            open=price,
            high=high,
            low=low,
            close=close,
            volume=vol,
            vwap=price + 0.5,
            bar_index=i,
            is_session_open=(i == 0),
            is_session_close=(i == count - 1),
            datetime_ist=dt_str
        ))
        price = close
    return events


def test_prefix_invariance_order_block():
    """
    PREFIX INVARIANCE TEST:
    Signals generated on prefix D[:T] must be strictly identical
    to signals generated up to T when full dataset D[:T+N] is streamed.
    """
    full_stream = generate_synthetic_stream(40)
    prefix_stream = full_stream[:20]

    # Run on prefix stream
    strat_prefix = OrderBlockRetestStrategy()
    strat_prefix.initialize("TATAPOWER")
    prefix_signals = []
    for evt in prefix_stream:
        sig = strat_prefix.on_market_event(evt)
        if sig:
            prefix_signals.append((sig.timestamp, sig.target_price, sig.stop_loss_price))

    # Run on full stream
    strat_full = OrderBlockRetestStrategy()
    strat_full.initialize("TATAPOWER")
    full_signals_up_to_t = []
    for idx, evt in enumerate(full_stream):
        sig = strat_full.on_market_event(evt)
        if sig and idx < 20:
            full_signals_up_to_t.append((sig.timestamp, sig.target_price, sig.stop_loss_price))

    # Prefix invariance must hold with 100% precision
    assert prefix_signals == full_signals_up_to_t, (
        f"Lookahead detected in OrderBlockRetestStrategy! Prefix signals: {prefix_signals}, Full signals: {full_signals_up_to_t}"
    )


def test_prefix_invariance_momentum_continuation():
    """
    PREFIX INVARIANCE TEST:
    Momentum Continuation must strictly use running session metrics,
    never accessing future daily high or low.
    """
    full_stream = generate_synthetic_stream(40)
    prefix_stream = full_stream[:25]

    strat_prefix = MomentumContinuationStrategy()
    strat_prefix.initialize("TATAPOWER")
    prefix_signals = []
    for evt in prefix_stream:
        sig = strat_prefix.on_market_event(evt)
        if sig:
            prefix_signals.append((sig.timestamp, sig.target_price, sig.stop_loss_price))

    strat_full = MomentumContinuationStrategy()
    strat_full.initialize("TATAPOWER")
    full_signals_up_to_t = []
    for idx, evt in enumerate(full_stream):
        sig = strat_full.on_market_event(evt)
        if sig and idx < 25:
            full_signals_up_to_t.append((sig.timestamp, sig.target_price, sig.stop_loss_price))

    assert prefix_signals == full_signals_up_to_t, (
        f"Lookahead detected in MomentumContinuationStrategy! Prefix: {prefix_signals}, Full: {full_signals_up_to_t}"
    )
