from typing import Tuple, Optional
from pydantic import BaseModel


class ExcursionResult(BaseModel):
    symbol: str
    previous_close: float
    session_open: float
    session_high: float
    session_low: float
    current_price: float
    change_pct: float                 # Genuine percentage change relative to previous day's close
    excursion_from_open_pct: float    # Movement relative to session open
    max_excursion_up: float           # max(0, High - Open)
    current_excursion_up: float       # max(0, Current - Open)
    max_excursion_down: float         # max(0, Open - Low)
    current_excursion_down: float     # max(0, Open - Current)
    dominant_direction: str           # 'BULLISH', 'BEARISH', 'CHOPPY'
    asymmetry_ratio: float            # Numeric ratio for sorting
    asymmetry_label: str              # e.g. "3.8:1" or "ONE-SIDED EXPANSION"
    normalized_strength: float        # Dominant excursion divided by historical frozen ADR


def compute_directional_excursion(
    symbol: str,
    open_price: float,
    high_price: float,
    low_price: float,
    current_price: float,
    frozen_adr: float = 4.0,
    previous_close: Optional[float] = None,
    asymmetry_min: float = 2.0
) -> ExcursionResult:
    """
    Computes directional excursion from session open normalized by historical ADR (completed sessions).
    Calculates true percentage change relative to previous close.
    Enforces OrderBlock's 2:1 asymmetry dominance hurdle with clean 'ONE-SIDED EXPANSION' handling
    when opposite movement is genuinely zero (no artificial 6,491:1 ratios).
    """
    # Excursions strictly measured from session open
    max_exc_up = max(0.0, round(high_price - open_price, 2))
    max_exc_down = max(0.0, round(open_price - low_price, 2))

    curr_exc_up = max(0.0, round(current_price - open_price, 2))
    curr_exc_down = max(0.0, round(open_price - current_price, 2))

    # True percentage change relative to previous day's close
    p_close = previous_close if (previous_close is not None and previous_close > 0) else open_price
    change_pct = round(((current_price - p_close) / p_close) * 100.0, 2)

    # Excursion percentage from session open
    s_open = open_price if open_price > 0 else current_price
    excursion_open_pct = round(((current_price - s_open) / s_open) * 100.0, 2)

    safe_adr = max(1.0, frozen_adr)
    MIN_TICK = 0.05

    # Case 1: Session open tick (no movement yet)
    if max_exc_up < MIN_TICK and max_exc_down < MIN_TICK:
        return ExcursionResult(
            symbol=symbol,
            previous_close=p_close,
            session_open=open_price,
            session_high=high_price,
            session_low=low_price,
            current_price=current_price,
            change_pct=change_pct,
            excursion_from_open_pct=0.0,
            max_excursion_up=0.0,
            current_excursion_up=0.0,
            max_excursion_down=0.0,
            current_excursion_down=0.0,
            dominant_direction="CHOPPY",
            asymmetry_ratio=1.0,
            asymmetry_label="1.0:1",
            normalized_strength=0.0
        )

    # Case 2: Bullish dominant (High - Open > Open - Low)
    if max_exc_up > max_exc_down:
        if max_exc_down < MIN_TICK:
            # Opposite movement is genuinely zero (no pullback below open)
            dominant_direction = "BULLISH"
            asymmetry_ratio = 999.0
            asymmetry_label = "ONE-SIDED EXPANSION"
            normalized_strength = round(max_exc_up / safe_adr, 4)
        else:
            ratio = round(max_exc_up / max_exc_down, 2)
            asymmetry_ratio = ratio
            asymmetry_label = f"{round(ratio, 1)}:1"
            if ratio >= asymmetry_min:
                dominant_direction = "BULLISH"
                normalized_strength = round(max_exc_up / safe_adr, 4)
            else:
                dominant_direction = "CHOPPY"
                normalized_strength = 0.0

    # Case 3: Bearish dominant (Open - Low > High - Open)
    elif max_exc_down > max_exc_up:
        if max_exc_up < MIN_TICK:
            # Opposite movement is genuinely zero (no pop above open)
            dominant_direction = "BEARISH"
            asymmetry_ratio = 999.0
            asymmetry_label = "ONE-SIDED EXPANSION"
            normalized_strength = round(max_exc_down / safe_adr, 4)
        else:
            ratio = round(max_exc_down / max_exc_up, 2)
            asymmetry_ratio = ratio
            asymmetry_label = f"{round(ratio, 1)}:1"
            if ratio >= asymmetry_min:
                dominant_direction = "BEARISH"
                normalized_strength = round(max_exc_down / safe_adr, 4)
            else:
                dominant_direction = "CHOPPY"
                normalized_strength = 0.0

    # Case 4: Symmetrical movement
    else:
        dominant_direction = "CHOPPY"
        asymmetry_ratio = 1.0
        asymmetry_label = "1.0:1"
        normalized_strength = 0.0

    return ExcursionResult(
        symbol=symbol,
        previous_close=p_close,
        session_open=open_price,
        session_high=high_price,
        session_low=low_price,
        current_price=current_price,
        change_pct=change_pct,
        excursion_from_open_pct=excursion_open_pct,
        max_excursion_up=max_exc_up,
        current_excursion_up=curr_exc_up,
        max_excursion_down=max_exc_down,
        current_excursion_down=curr_exc_down,
        dominant_direction=dominant_direction,
        asymmetry_ratio=asymmetry_ratio,
        asymmetry_label=asymmetry_label,
        normalized_strength=normalized_strength
    )
