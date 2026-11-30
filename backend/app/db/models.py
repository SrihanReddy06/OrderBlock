import datetime
from typing import Optional, List
from sqlalchemy import (
    String, Numeric, Integer, Boolean, DateTime, Date, BigInteger,
    ForeignKey, Text, JSON, func
)
from sqlalchemy.orm import Mapped, mapped_column, relationship
from backend.app.db.base import Base


class Instrument(Base):
    __tablename__ = "instruments"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    symbol: Mapped[str] = mapped_column(String(32), unique=True, index=True, nullable=False)
    trading_symbol: Mapped[str] = mapped_column(String(64), nullable=False)
    company_name: Mapped[str] = mapped_column(String(128), nullable=False)
    sector: Mapped[str] = mapped_column(String(64), index=True, nullable=False)
    lot_size: Mapped[int] = mapped_column(Integer, default=1, nullable=False)
    tick_size: Mapped[float] = mapped_column(Numeric(6, 2), default=0.05, nullable=False)
    is_fno_eligible: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    has_event_today: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    adr_50: Mapped[float] = mapped_column(Numeric(10, 2), default=0.00, nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


class HistoricalDaily(Base):
    __tablename__ = "historical_daily"

    id: Mapped[int] = mapped_column(Integer().with_variant(BigInteger, "postgresql"), primary_key=True, autoincrement=True)
    symbol: Mapped[str] = mapped_column(String(32), ForeignKey("instruments.symbol", ondelete="CASCADE"), index=True, nullable=False)
    date: Mapped[datetime.date] = mapped_column(Date, index=True, nullable=False)
    open: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    high: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    low: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    close: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    volume: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    daily_range: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)


class Candle5m(Base):
    __tablename__ = "candles_5m"

    id: Mapped[int] = mapped_column(Integer().with_variant(BigInteger, "postgresql"), primary_key=True, autoincrement=True)
    symbol: Mapped[str] = mapped_column(String(32), ForeignKey("instruments.symbol", ondelete="CASCADE"), index=True, nullable=False)
    timestamp: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), index=True, nullable=False)
    open: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    high: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    low: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    close: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    volume: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    vwap: Mapped[Optional[float]] = mapped_column(Numeric(10, 2), nullable=True)
    is_closed: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class Candle1m(Base):
    __tablename__ = "candles_1m"

    id: Mapped[int] = mapped_column(Integer().with_variant(BigInteger, "postgresql"), primary_key=True, autoincrement=True)
    symbol: Mapped[str] = mapped_column(String(32), ForeignKey("instruments.symbol", ondelete="CASCADE"), index=True, nullable=False)
    timestamp: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), index=True, nullable=False)
    open: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    high: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    low: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    close: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    volume: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    vwap: Mapped[Optional[float]] = mapped_column(Numeric(10, 2), nullable=True)
    is_closed: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)


class MarketRanking(Base):
    __tablename__ = "market_rankings"

    id: Mapped[int] = mapped_column(Integer().with_variant(BigInteger, "postgresql"), primary_key=True, autoincrement=True)
    snapshot_time: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), index=True, nullable=False)
    symbol: Mapped[str] = mapped_column(String(32), ForeignKey("instruments.symbol", ondelete="CASCADE"), index=True, nullable=False)
    ltp: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    change_pct: Mapped[float] = mapped_column(Numeric(6, 2), nullable=False)
    session_open: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    session_high: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    session_low: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    excursion_up: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    excursion_down: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    dominant_direction: Mapped[str] = mapped_column(String(16), index=True, nullable=False)  # 'BULLISH', 'BEARISH', 'CHOPPY'
    asymmetry_ratio: Mapped[float] = mapped_column(Numeric(6, 2), nullable=False)
    strength_score: Mapped[float] = mapped_column(Numeric(8, 4), nullable=False)
    rank_in_direction: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    percentile_rank: Mapped[float] = mapped_column(Numeric(5, 2), nullable=False)
    is_top_contender: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    is_selected_pick: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)


class OrderBlock(Base):
    __tablename__ = "order_blocks"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    symbol: Mapped[str] = mapped_column(String(32), ForeignKey("instruments.symbol", ondelete="CASCADE"), index=True, nullable=False)
    timeframe: Mapped[str] = mapped_column(String(8), default="5m", nullable=False)
    ob_type: Mapped[str] = mapped_column(String(16), nullable=False)  # 'BULLISH', 'BEARISH'
    formation_bar_time: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    confirmation_bar_time: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    high_boundary: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    low_boundary: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    zone_entry_z: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    invalidation_level: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    has_fvg: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    displacement_atr_mult: Mapped[Optional[float]] = mapped_column(Numeric(6, 2), nullable=True)
    status: Mapped[str] = mapped_column(String(16), default="UNTESTED", index=True, nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )


class LiquidityLevel(Base):
    __tablename__ = "liquidity_levels"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    order_block_id: Mapped[str] = mapped_column(String(64), ForeignKey("order_blocks.id", ondelete="CASCADE"), index=True, nullable=False)
    symbol: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    setup_direction: Mapped[str] = mapped_column(String(16), nullable=False)
    level_z: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    level_s1: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    level_s2: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    level_s3: Mapped[Optional[float]] = mapped_column(Numeric(10, 2), nullable=True)
    level_s4: Mapped[Optional[float]] = mapped_column(Numeric(10, 2), nullable=True)
    level_r1: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    level_r2: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    level_r3: Mapped[Optional[float]] = mapped_column(Numeric(10, 2), nullable=True)
    level_r4: Mapped[Optional[float]] = mapped_column(Numeric(10, 2), nullable=True)
    gross_risk_reward: Mapped[float] = mapped_column(Numeric(6, 2), nullable=False)


class AdvisorPlan(Base):
    __tablename__ = "advisor_plans"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    generated_at: Mapped[datetime.datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    user_capital: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    risk_pct: Mapped[float] = mapped_column(Numeric(4, 2), nullable=False)
    broker_name: Mapped[str] = mapped_column(String(32), default="GROWW", nullable=False)
    symbol: Mapped[str] = mapped_column(String(32), nullable=False)
    direction: Mapped[str] = mapped_column(String(16), nullable=False)
    is_no_trade: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    rejection_reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    entry_price: Mapped[Optional[float]] = mapped_column(Numeric(10, 2), nullable=True)
    target_price: Mapped[Optional[float]] = mapped_column(Numeric(10, 2), nullable=True)
    stop_loss: Mapped[Optional[float]] = mapped_column(Numeric(10, 2), nullable=True)
    break_even_price: Mapped[Optional[float]] = mapped_column(Numeric(10, 2), nullable=True)
    quantity: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    capital_required: Mapped[Optional[float]] = mapped_column(Numeric(12, 2), nullable=True)
    gross_potential_profit: Mapped[Optional[float]] = mapped_column(Numeric(10, 2), nullable=True)
    total_charges_target: Mapped[Optional[float]] = mapped_column(Numeric(10, 2), nullable=True)
    total_charges_sl: Mapped[Optional[float]] = mapped_column(Numeric(10, 2), nullable=True)
    estimated_slippage: Mapped[Optional[float]] = mapped_column(Numeric(10, 2), nullable=True)
    net_potential_profit: Mapped[Optional[float]] = mapped_column(Numeric(10, 2), nullable=True)
    estimated_sl_cost: Mapped[Optional[float]] = mapped_column(Numeric(10, 2), nullable=True)
    net_risk_reward: Mapped[Optional[float]] = mapped_column(Numeric(6, 2), nullable=True)
    confirmation_conditions: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)
    reasons: Mapped[Optional[list]] = mapped_column(JSON, nullable=True)


class PaperAccount(Base):
    __tablename__ = "paper_accounts"

    id: Mapped[str] = mapped_column(String(32), primary_key=True)
    account_name: Mapped[str] = mapped_column(String(64), nullable=False)
    initial_balance: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    available_balance: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class Trade(Base):
    __tablename__ = "trades"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    plan_id: Mapped[Optional[str]] = mapped_column(String(64), ForeignKey("advisor_plans.id"), nullable=True)
    account_id: Mapped[Optional[str]] = mapped_column(String(32), ForeignKey("paper_accounts.id"), nullable=True)
    symbol: Mapped[str] = mapped_column(String(32), index=True, nullable=False)
    trade_type: Mapped[str] = mapped_column(String(16), default="PAPER", nullable=False)
    direction: Mapped[str] = mapped_column(String(16), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="WAITING_FOR_ENTRY", index=True, nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    planned_entry: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    actual_entry: Mapped[Optional[float]] = mapped_column(Numeric(10, 2), nullable=True)
    planned_target: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    planned_stop_loss: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    actual_exit: Mapped[Optional[float]] = mapped_column(Numeric(10, 2), nullable=True)
    entry_time: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    exit_time: Mapped[Optional[datetime.datetime]] = mapped_column(DateTime(timezone=True), nullable=True)
    gross_pnl: Mapped[float] = mapped_column(Numeric(10, 2), default=0.00, nullable=False)
    brokerage_and_taxes: Mapped[float] = mapped_column(Numeric(10, 2), default=0.00, nullable=False)
    net_pnl: Mapped[float] = mapped_column(Numeric(10, 2), default=0.00, nullable=False)
    exit_reason: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)


class DailyADRSnapshot(Base):
    __tablename__ = "daily_adr_snapshots"

    id: Mapped[int] = mapped_column(Integer().with_variant(BigInteger, "postgresql"), primary_key=True, autoincrement=True)
    symbol: Mapped[str] = mapped_column(String(32), ForeignKey("instruments.symbol", ondelete="CASCADE"), index=True, nullable=False)
    session_date: Mapped[datetime.date] = mapped_column(Date, index=True, nullable=False)
    adr_value: Mapped[float] = mapped_column(Numeric(10, 2), nullable=False)
    lookback_sessions: Mapped[int] = mapped_column(Integer, default=35, nullable=False)
    is_frozen: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class HistoricalFeeConfiguration(Base):
    __tablename__ = "historical_fee_configurations"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    broker_name: Mapped[str] = mapped_column(String(32), default="GROWW", index=True, nullable=False)
    segment: Mapped[str] = mapped_column(String(32), default="EQUITY_INTRADAY", nullable=False)
    effective_from: Mapped[datetime.date] = mapped_column(Date, nullable=False)
    effective_to: Mapped[Optional[datetime.date]] = mapped_column(Date, nullable=True)
    brokerage_rate_pct: Mapped[float] = mapped_column(Numeric(6, 4), default=0.001, nullable=False)
    brokerage_flat_cap: Mapped[float] = mapped_column(Numeric(10, 2), default=20.00, nullable=False)
    brokerage_minimum: Mapped[float] = mapped_column(Numeric(10, 2), default=5.00, nullable=False)
    brokerage_turnover_cap_pct: Mapped[float] = mapped_column(Numeric(6, 4), default=0.025, nullable=False)
    stt_sell_rate_pct: Mapped[float] = mapped_column(Numeric(8, 6), default=0.00025, nullable=False)
    exchange_txn_rate_pct: Mapped[float] = mapped_column(Numeric(8, 6), default=0.0000297, nullable=False)
    sebi_rate_pct: Mapped[float] = mapped_column(Numeric(10, 8), default=0.000001, nullable=False)
    ipft_rate_pct: Mapped[float] = mapped_column(Numeric(10, 8), default=0.0000001, nullable=False)
    stamp_duty_buy_rate_pct: Mapped[float] = mapped_column(Numeric(8, 6), default=0.00003, nullable=False)
    gst_rate_pct: Mapped[float] = mapped_column(Numeric(6, 4), default=0.18, nullable=False)


class BacktestRun(Base):
    __tablename__ = "backtest_runs"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    created_at: Mapped[datetime.datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    symbol_universe: Mapped[str] = mapped_column(String(64), default="NSE_FNO", nullable=False)
    start_date: Mapped[datetime.date] = mapped_column(Date, nullable=False)
    end_date: Mapped[datetime.date] = mapped_column(Date, nullable=False)
    initial_capital: Mapped[float] = mapped_column(Numeric(12, 2), nullable=False)
    total_trades: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    win_trades: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    loss_trades: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    win_rate_pct: Mapped[float] = mapped_column(Numeric(6, 2), default=0.00, nullable=False)
    profit_factor: Mapped[float] = mapped_column(Numeric(6, 2), default=0.00, nullable=False)
    net_expectancy: Mapped[float] = mapped_column(Numeric(8, 2), default=0.00, nullable=False)
    max_drawdown_pct: Mapped[float] = mapped_column(Numeric(6, 2), default=0.00, nullable=False)
    total_net_pnl: Mapped[float] = mapped_column(Numeric(12, 2), default=0.00, nullable=False)
    total_fees_paid: Mapped[float] = mapped_column(Numeric(12, 2), default=0.00, nullable=False)
    config_params: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)
