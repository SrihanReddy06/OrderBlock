from typing import Dict, List, Optional
from pydantic import BaseModel
from backend.app.services.quant.order_block import OrderBlockZone


class LiquidityLevelSet(BaseModel):
    order_block_id: str
    symbol: str
    direction: str  # 'BULLISH' or 'BEARISH'
    z_level: float  # Zone entry price
    s1: float       # Invalidation / SL
    s2: Optional[float] = None  # Support 2
    s3: Optional[float] = None  # Support 3
    s4: Optional[float] = None  # Support 4
    r1: float       # Resistance 1 (First liquidity pool)
    r2: float       # Resistance 2 (Primary target)
    r3: Optional[float] = None  # Resistance 3 (Fib 1.618 extension)
    r4: Optional[float] = None  # Resistance 4 (Major daily target)
    gross_risk_reward: float
    is_opening_range_break: bool = False


def generate_liquidity_levels(
    ob: OrderBlockZone,
    session_open: float,
    session_high: float,
    session_low: float,
    first_15m_high: Optional[float] = None,
    first_15m_low: Optional[float] = None,
    previous_day_high: Optional[float] = None,
    previous_day_low: Optional[float] = None
) -> LiquidityLevelSet:
    """
    Generates Z, S1-S4, R1-R4 levels on the correct side of entry, ordered logically.
    Allows nullable targets when higher projections are unavailable.
    """
    z = ob.zone_entry_z
    risk_distance = max(0.20, abs(z - ob.invalidation_level))

    if ob.ob_type == "BULLISH":
        # Bullish setup:
        # Stop loss: S1 < Z
        s1_val = round(ob.invalidation_level, 2)
        s2_val = round(s1_val - (risk_distance * 0.75), 2)
        s3_val = round(s2_val - (risk_distance * 1.0), 2)
        s4_val = round(min(session_low, s3_val - risk_distance), 2) if session_low < s3_val else None

        # Targets strictly above Z and logically ordered: Z < R1 < R2 < R3 < R4
        r1_val = round(z + (risk_distance * 1.0), 2)

        # Primary target R2: First 15m Opening Range High (ORH) or Session High, guaranteed > R1
        base_target_2 = first_15m_high if (first_15m_high and first_15m_high > r1_val) else max(session_high, z + (risk_distance * 2.0))
        r2_val = round(max(r1_val + 0.10, base_target_2), 2)

        # Extended targets R3 (1.618 Fib) & R4 (PDH / 2.618 Fib)
        r3_val = round(max(r2_val + 0.10, z + (risk_distance * 1.618 * 2.0)), 2)
        r4_val = round(max(r3_val + 0.10, previous_day_high or (z + (risk_distance * 2.618 * 2.0))), 2)

        gross_rr = round((r2_val - z) / risk_distance, 2)
        is_or_break = (first_15m_high is not None) and (session_high > first_15m_high)

        return LiquidityLevelSet(
            order_block_id=ob.id,
            symbol=ob.symbol,
            direction="BULLISH",
            z_level=z,
            s1=s1_val,
            s2=s2_val,
            s3=s3_val,
            s4=s4_val,
            r1=r1_val,
            r2=r2_val,
            r3=r3_val,
            r4=r4_val,
            gross_risk_reward=max(0.1, gross_rr),
            is_opening_range_break=is_or_break
        )
    else:
        # Bearish setup:
        # Invalidation / Stop loss: R1 > Z
        r1_val = round(ob.invalidation_level, 2)
        r2_val = round(r1_val + (risk_distance * 0.75), 2)
        r3_val = round(r2_val + (risk_distance * 1.0), 2)
        r4_val = round(max(session_high, r3_val + risk_distance), 2) if session_high > r3_val else None

        # Targets strictly below Z and logically ordered: Z > S1 > S2 > S3 > S4
        s1_val = round(z - (risk_distance * 1.0), 2)

        # Primary target S2: First 15m Opening Range Low (ORL) or Session Low, guaranteed < S1
        base_target_2 = first_15m_low if (first_15m_low and first_15m_low < s1_val) else min(session_low, z - (risk_distance * 2.0))
        s2_val = round(min(s1_val - 0.10, base_target_2), 2)

        s3_val = round(min(s2_val - 0.10, z - (risk_distance * 1.618 * 2.0)), 2)
        s4_val = round(min(s3_val - 0.10, previous_day_low or (z - (risk_distance * 2.618 * 2.0))), 2)

        gross_rr = round((z - s2_val) / risk_distance, 2)
        is_or_break = (first_15m_low is not None) and (session_low < first_15m_low)

        return LiquidityLevelSet(
            order_block_id=ob.id,
            symbol=ob.symbol,
            direction="BEARISH",
            z_level=z,
            s1=s1_val,
            s2=s2_val,
            s3=s3_val,
            s4=s4_val,
            r1=r1_val,
            r2=r2_val,
            r3=r3_val,
            r4=r4_val,
            gross_risk_reward=max(0.1, gross_rr),
            is_opening_range_break=is_or_break
        )
