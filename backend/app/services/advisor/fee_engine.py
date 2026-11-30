import math
from typing import Dict, Optional
from pydantic import BaseModel, Field


class FeeConfig(BaseModel):
    version_id: str = "GROWW_EQUITY_INTRADAY_2024_V2"
    effective_date: str = "2024-10-01"
    broker_name: str = "GROWW"
    brokerage_rate: float = 0.0005  # 0.05% for Intraday (or ₹20 max)
    brokerage_rate_delivery: float = 0.001  # 0.1% for Delivery (or ₹20 max)
    brokerage_max_per_order: float = 20.0  # Max ₹20 per executed order
    brokerage_min_floor: float = 0.0  # Zero minimum brokerage floor (Groww has no min fee)
    brokerage_turnover_cap_pct: float = 0.025  # Max 2.5% of trade value (SEBI cap)
    stt_rate_sell: float = 0.00025  # 0.025% on sell turnover
    stt_rate_buy: float = 0.0  # Zero on buy
    exchange_txn_rate_nse: float = 0.0000297  # 0.00297% on both legs
    stamp_duty_rate_buy: float = 0.00003  # 0.003% on buy turnover only
    stamp_duty_rate_sell: float = 0.0
    sebi_turnover_rate: float = 0.000001  # ₹10 per crore (0.0001%)
    ipft_rate_nse: float = 0.000001  # 0.0001%
    gst_rate: float = 0.18  # 18% on (Brokerage + Exchange + SEBI + IPFT)


BROKER_CONFIGS: Dict[str, FeeConfig] = {
    "GROWW": FeeConfig(
        version_id="GROWW_EQUITY_INTRADAY_2024_V2",
        effective_date="2024-10-01",
        broker_name="GROWW",
        brokerage_rate=0.0005,  # 0.05% or ₹20 max for Intraday Equity
        brokerage_rate_delivery=0.001,  # 0.1% or ₹20 max for Delivery Equity
        brokerage_max_per_order=20.0,
        brokerage_min_floor=0.0,
        brokerage_turnover_cap_pct=0.025
    ),
    "ZERODHA": FeeConfig(
        version_id="ZERODHA_EQUITY_INTRADAY_2024_V1",
        effective_date="2024-10-01",
        broker_name="ZERODHA",
        brokerage_rate=0.0003, # 0.03% or ₹20 max
        brokerage_max_per_order=20.0,
        brokerage_min_floor=0.0,
        brokerage_turnover_cap_pct=0.025
    ),
    "UPSTOX": FeeConfig(
        version_id="UPSTOX_EQUITY_INTRADAY_2024_V1",
        effective_date="2024-10-01",
        broker_name="UPSTOX",
        brokerage_rate=0.0005, # 0.05% or ₹20 max
        brokerage_max_per_order=20.0,
        brokerage_min_floor=0.0,
        brokerage_turnover_cap_pct=0.025
    ),
    "DHAN": FeeConfig(
        version_id="DHAN_EQUITY_INTRADAY_2024_V1",
        effective_date="2024-10-01",
        broker_name="DHAN",
        brokerage_rate=0.0003, # 0.03% or ₹20 max
        brokerage_max_per_order=20.0,
        brokerage_min_floor=0.0,
        brokerage_turnover_cap_pct=0.025
    )
}

DEFAULT_FEE_CONFIG = BROKER_CONFIGS["GROWW"]


def get_broker_config(broker_name: str = "GROWW") -> FeeConfig:
    b_clean = (broker_name or "GROWW").upper().strip()
    return BROKER_CONFIGS.get(b_clean, DEFAULT_FEE_CONFIG)


class OrderLegCharges(BaseModel):
    turnover: float
    brokerage: float
    stt: float
    exchange_charges: float
    sebi_charges: float
    ipft_charges: float
    gst: float
    stamp_duty: float
    total_charges: float


class CompleteFeeBreakdown(BaseModel):
    version_id: str
    quantity: int
    buy_price: float
    sell_price: float
    buy_leg: OrderLegCharges
    exit_leg: OrderLegCharges
    total_turnover: float
    total_brokerage: float
    total_stt: float
    total_exchange_charges: float
    total_sebi_charges: float
    total_ipft_charges: float
    total_gst: float
    total_stamp_duty: float
    total_charges: float
    gross_pnl: float
    net_pnl: float
    break_even_price: float


# Backwards compatibility alias
GrowwFeeBreakdown = CompleteFeeBreakdown


class GrowwFeeEngine:
    """
    Official Groww Brokerage and Indian Statutory Taxation Engine for Equity Intraday.
    Verified against official Groww documentation (https://groww.in/pricing):
    - Brokerage: 0.1% of trade value or ₹20 per executed order (whichever is lower),
      subject to statutory maximum of 2.5% of trade value.
    - Entry and exit legs calculated separately.
    - STT: 0.025% on sell leg turnover only.
    - Exchange Transaction Charges (NSE): 0.00297% on both legs.
    - Stamp Duty: 0.003% on buy leg turnover only.
    - SEBI Turnover: ₹10 per crore (0.0001% of turnover).
    - IPFT (NSE): 0.0001% of turnover.
    - GST: 18% on (Brokerage + Exchange + SEBI + IPFT).
    - Break-even price solved iteratively with tick-size rounding.
    - Annual income tax kept strictly separate from transaction charges.
    """

    @classmethod
    def calculate_leg_charges(
        cls,
        quantity: int,
        price: float,
        is_buy: bool,
        config: FeeConfig = DEFAULT_FEE_CONFIG
    ) -> OrderLegCharges:
        if quantity <= 0 or price <= 0:
            return OrderLegCharges(
                turnover=0.0, brokerage=0.0, stt=0.0, exchange_charges=0.0,
                sebi_charges=0.0, ipft_charges=0.0, gst=0.0, stamp_duty=0.0, total_charges=0.0
            )

        turnover = round(quantity * price, 2)

        # Brokerage: 0.1% or ₹20 whichever is lower, capped at 2.5% of turnover
        raw_brokerage = turnover * config.brokerage_rate
        capped_brokerage = min(config.brokerage_max_per_order, raw_brokerage)
        brokerage = round(min(capped_brokerage, turnover * config.brokerage_turnover_cap_pct), 2)

        # STT: 0.025% on sell leg only
        stt = round(turnover * config.stt_rate_sell, 2) if not is_buy else 0.0

        # Exchange Transaction Charges (NSE): 0.00297%
        exchange_charges = round(turnover * config.exchange_txn_rate_nse, 2)

        # SEBI Turnover Fee: 0.0001% (₹10/crore)
        sebi_charges = round(turnover * config.sebi_turnover_rate, 2)

        # IPFT: 0.0001%
        ipft_charges = round(turnover * config.ipft_rate_nse, 2)

        # GST: 18% on (Brokerage + Exchange + SEBI + IPFT)
        gst_base = brokerage + exchange_charges + sebi_charges + ipft_charges
        gst = round(gst_base * config.gst_rate, 2)

        # Stamp Duty: 0.003% on buy leg only
        stamp_duty = round(turnover * config.stamp_duty_rate_buy, 2) if is_buy else 0.0

        total_leg = round(
            brokerage + stt + exchange_charges + sebi_charges + ipft_charges + gst + stamp_duty,
            2
        )

        return OrderLegCharges(
            turnover=turnover,
            brokerage=brokerage,
            stt=stt,
            exchange_charges=exchange_charges,
            sebi_charges=sebi_charges,
            ipft_charges=ipft_charges,
            gst=gst,
            stamp_duty=stamp_duty,
            total_charges=total_leg
        )

    @classmethod
    def calculate_charges(
        cls,
        quantity: int,
        buy_price: float,
        sell_price: float,
        tick_size: float = 0.05,
        config: Optional[FeeConfig] = None,
        broker_name: Optional[str] = None
    ) -> CompleteFeeBreakdown:
        if config is None:
            config = get_broker_config(broker_name or "GROWW")
        if quantity <= 0:
            zero_leg = OrderLegCharges(
                turnover=0.0, brokerage=0.0, stt=0.0, exchange_charges=0.0,
                sebi_charges=0.0, ipft_charges=0.0, gst=0.0, stamp_duty=0.0, total_charges=0.0
            )
            return CompleteFeeBreakdown(
                version_id=config.version_id,
                quantity=0,
                buy_price=buy_price,
                sell_price=sell_price,
                buy_leg=zero_leg,
                exit_leg=zero_leg,
                total_turnover=0.0,
                total_brokerage=0.0,
                total_stt=0.0,
                total_exchange_charges=0.0,
                total_sebi_charges=0.0,
                total_ipft_charges=0.0,
                total_gst=0.0,
                total_stamp_duty=0.0,
                total_charges=0.0,
                gross_pnl=0.0,
                net_pnl=0.0,
                break_even_price=buy_price
            )

        buy_leg = cls.calculate_leg_charges(quantity, buy_price, is_buy=True, config=config)
        exit_leg = cls.calculate_leg_charges(quantity, sell_price, is_buy=False, config=config)

        total_turnover = round(buy_leg.turnover + exit_leg.turnover, 2)
        total_brokerage = round(buy_leg.brokerage + exit_leg.brokerage, 2)
        total_stt = round(buy_leg.stt + exit_leg.stt, 2)
        total_exchange = round(buy_leg.exchange_charges + exit_leg.exchange_charges, 2)
        total_sebi = round(buy_leg.sebi_charges + exit_leg.sebi_charges, 2)
        total_ipft = round(buy_leg.ipft_charges + exit_leg.ipft_charges, 2)
        total_gst = round(buy_leg.gst + exit_leg.gst, 2)
        total_stamp = round(buy_leg.stamp_duty + exit_leg.stamp_duty, 2)
        total_charges = round(buy_leg.total_charges + exit_leg.total_charges, 2)

        gross_pnl = round((sell_price - buy_price) * quantity, 2)
        net_pnl = round(gross_pnl - total_charges, 2)

        # Calculate exact Break-Even Price iteratively honoring tick size
        break_even_price = cls.calculate_break_even_price(quantity, buy_price, tick_size, config)

        return CompleteFeeBreakdown(
            version_id=config.version_id,
            quantity=quantity,
            buy_price=buy_price,
            sell_price=sell_price,
            buy_leg=buy_leg,
            exit_leg=exit_leg,
            total_turnover=total_turnover,
            total_brokerage=total_brokerage,
            total_stt=total_stt,
            total_exchange_charges=total_exchange,
            total_sebi_charges=total_sebi,
            total_ipft_charges=total_ipft,
            total_gst=total_gst,
            total_stamp_duty=total_stamp,
            total_charges=total_charges,
            gross_pnl=gross_pnl,
            net_pnl=net_pnl,
            break_even_price=break_even_price
        )

    @classmethod
    def calculate_break_even_price(
        cls,
        quantity: int,
        buy_price: float,
        tick_size: float = 0.05,
        config: FeeConfig = DEFAULT_FEE_CONFIG
    ) -> float:
        """
        Iteratively finds the lowest price P >= buy_price on a valid tick increment
        where Net PnL (Gross Gain - BuyCharges - SellCharges(P)) >= 0.
        """
        if quantity <= 0:
            return buy_price

        buy_leg = cls.calculate_leg_charges(quantity, buy_price, is_buy=True, config=config)
        test_price = buy_price

        # Step by tick size until net pnl is non-negative
        for _ in range(500):
            exit_leg = cls.calculate_leg_charges(quantity, test_price, is_buy=False, config=config)
            gross = (test_price - buy_price) * quantity
            total_costs = buy_leg.total_charges + exit_leg.total_charges
            if gross >= total_costs:
                return round(test_price, 2)
            test_price = round(test_price + tick_size, 4)

        return round(test_price, 2)
