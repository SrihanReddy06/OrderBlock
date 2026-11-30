import datetime
from typing import Dict, List, Optional, Tuple, Any
from pydantic import BaseModel, Field


class RiskGuardCheckResult(BaseModel):
    is_approved: bool
    rejection_code: Optional[str] = None
    reason: str
    risk_warnings: List[str] = []
    adjusted_quantity: int
    allowed_risk_rupees: float
    current_daily_loss: float
    current_open_positions_count: int
    sector_positions_count: int


class RiskGuardEngine:
    """
    Portfolio Risk & Capital Protection Guard:
    Enforces non-negotiable institutional risk guardrails:
    - 1.0% max risk per trade ceiling
    - 2.5% daily drawdown circuit breaker
    - 6.0% weekly loss circuit breaker
    - 10.0% absolute portfolio drawdown ceiling
    - Max 3 concurrent positions
    - Max 2 concurrent positions per sector
    - 10.0% mandatory cash reservation
    - Market data failure and gap-risk protection
    """

    MAX_RISK_PER_TRADE_PCT = 1.00
    DAILY_LOSS_LIMIT_PCT = 2.50
    WEEKLY_LOSS_LIMIT_PCT = 6.00
    MAX_PORTFOLIO_DRAWDOWN_PCT = 10.00
    MAX_CONCURRENT_POSITIONS = 3
    MAX_POSITIONS_PER_SECTOR = 2
    MIN_CASH_RESERVE_PCT = 10.00

    @classmethod
    def validate_trade_risk(
        cls,
        symbol: str,
        sector: str,
        proposed_quantity: int,
        entry_price: float,
        stop_loss_price: float,
        portfolio_capital: float,
        user_max_risk_rupees: Optional[float] = None,
        realized_daily_pnl: float = 0.0,
        realized_weekly_pnl: float = 0.0,
        current_drawdown_pct: float = 0.0,
        active_positions: Optional[List[Dict[str, Any]]] = None,
        is_market_data_fresh: bool = True,
        is_high_volatility_session: bool = False
    ) -> RiskGuardCheckResult:
        warnings = []
        active = active_positions or []

        # 1. Market Data Freshness Lock
        if not is_market_data_fresh:
            return RiskGuardCheckResult(
                is_approved=False,
                rejection_code="DATA_FEED_LOCKED",
                reason="Market data feed is offline or stale (>15 min latency). All trade entries are locked to prevent capital loss.",
                risk_warnings=["Live exchange feeds must be synchronized before execution."],
                adjusted_quantity=0,
                allowed_risk_rupees=0.0,
                current_daily_loss=abs(min(0.0, realized_daily_pnl)),
                current_open_positions_count=len(active),
                sector_positions_count=sum(1 for p in active if p.get("sector") == sector)
            )

        # 2. Daily Loss Limit Circuit Breaker (2.5% of Capital)
        daily_loss_ceiling = portfolio_capital * (cls.DAILY_LOSS_LIMIT_PCT / 100.0)
        current_daily_loss = abs(min(0.0, realized_daily_pnl))
        if current_daily_loss >= daily_loss_ceiling:
            return RiskGuardCheckResult(
                is_approved=False,
                rejection_code="DAILY_LOSS_BREAKER_TRIGGERED",
                reason=f"Daily loss limit (₹{daily_loss_ceiling:.2f}) reached. Realized daily loss is -₹{current_daily_loss:.2f}. Emergency trading suspension active for the remainder of the session.",
                risk_warnings=["Daily circuit breaker active. Preserving remaining capital."],
                adjusted_quantity=0,
                allowed_risk_rupees=0.0,
                current_daily_loss=current_daily_loss,
                current_open_positions_count=len(active),
                sector_positions_count=sum(1 for p in active if p.get("sector") == sector)
            )

        # 3. Weekly Loss Limit Circuit Breaker (6.0% of Capital)
        weekly_loss_ceiling = portfolio_capital * (cls.WEEKLY_LOSS_LIMIT_PCT / 100.0)
        current_weekly_loss = abs(min(0.0, realized_weekly_pnl))
        if current_weekly_loss >= weekly_loss_ceiling:
            return RiskGuardCheckResult(
                is_approved=False,
                rejection_code="WEEKLY_LOSS_BREAKER_TRIGGERED",
                reason=f"Weekly loss ceiling (₹{weekly_loss_ceiling:.2f}) breached. Strategy execution halted for remainder of week.",
                risk_warnings=["Weekly circuit breaker active."],
                adjusted_quantity=0,
                allowed_risk_rupees=0.0,
                current_daily_loss=current_daily_loss,
                current_open_positions_count=len(active),
                sector_positions_count=sum(1 for p in active if p.get("sector") == sector)
            )

        # 4. Portfolio Maximum Drawdown Ceiling (10.0%)
        if current_drawdown_pct >= cls.MAX_PORTFOLIO_DRAWDOWN_PCT:
            return RiskGuardCheckResult(
                is_approved=False,
                rejection_code="PORTFOLIO_DRAWDOWN_BREACH",
                reason=f"Portfolio drawdown ({current_drawdown_pct:.2f}%) exceeds the absolute 10.0% risk ceiling. Trading halted.",
                risk_warnings=["Maximum drawdown limit breached."],
                adjusted_quantity=0,
                allowed_risk_rupees=0.0,
                current_daily_loss=current_daily_loss,
                current_open_positions_count=len(active),
                sector_positions_count=sum(1 for p in active if p.get("sector") == sector)
            )

        # 5. Concurrent Positions Limit (Max 3 Total)
        if len(active) >= cls.MAX_CONCURRENT_POSITIONS:
            return RiskGuardCheckResult(
                is_approved=False,
                rejection_code="CONCURRENT_POSITION_LIMIT",
                reason=f"Maximum concurrent position limit ({cls.MAX_CONCURRENT_POSITIONS}) reached. Wait for an existing position to close.",
                risk_warnings=["Portfolio at maximum active capacity."],
                adjusted_quantity=0,
                allowed_risk_rupees=0.0,
                current_daily_loss=current_daily_loss,
                current_open_positions_count=len(active),
                sector_positions_count=sum(1 for p in active if p.get("sector") == sector)
            )

        # 6. Sector Concentration Limit (Max 2 in Same Sector)
        sector_active = sum(1 for p in active if p.get("sector") == sector)
        if sector_active >= cls.MAX_POSITIONS_PER_SECTOR:
            return RiskGuardCheckResult(
                is_approved=False,
                rejection_code="SECTOR_CONCENTRATION_LIMIT",
                reason=f"Sector '{sector}' already has {sector_active} active positions (max {cls.MAX_POSITIONS_PER_SECTOR}). Diversification constraint applied.",
                risk_warnings=[f"Avoid over-concentrating in {sector} equities."],
                adjusted_quantity=0,
                allowed_risk_rupees=0.0,
                current_daily_loss=current_daily_loss,
                current_open_positions_count=len(active),
                sector_positions_count=sector_active
            )

        # 7. Sizing & Risk per Trade Validation
        risk_dist = max(0.05, entry_price - stop_loss_price)
        max_allowed_risk_rupees = portfolio_capital * (cls.MAX_RISK_PER_TRADE_PCT / 100.0)

        # User risk limit cannot override the 1.0% institutional safety ceiling
        if user_max_risk_rupees is not None:
            max_allowed_risk_rupees = min(max_allowed_risk_rupees, user_max_risk_rupees)

        # Capital reservation: Available capital must retain at least 10% in cash
        max_allocatable_capital = portfolio_capital * ((100.0 - cls.MIN_CASH_RESERVE_PCT) / 100.0)
        current_invested = sum(p.get("invested_amount", 0.0) for p in active)
        remaining_capital = max(0.0, max_allocatable_capital - current_invested)

        max_qty_by_risk = int(max_allowed_risk_rupees // risk_dist)
        max_qty_by_capital = int(remaining_capital // entry_price)
        final_qty = min(proposed_quantity, max_qty_by_risk, max_qty_by_capital)

        if final_qty < 1:
            return RiskGuardCheckResult(
                is_approved=False,
                rejection_code="INSUFFICIENT_RISK_BUDGET",
                reason=f"Risk distance (₹{risk_dist:.2f}) requires ₹{risk_dist:.2f} risk, but allowable risk budget is ₹{max_allowed_risk_rupees:.2f}.",
                risk_warnings=["Whole-share sizing cannot satisfy the 1.0% risk cap."],
                adjusted_quantity=0,
                allowed_risk_rupees=max_allowed_risk_rupees,
                current_daily_loss=current_daily_loss,
                current_open_positions_count=len(active),
                sector_positions_count=sector_active
            )

        if is_high_volatility_session:
            warnings.append("HIGH_VOLATILITY: Widened intraday ATR detected. Gap-risk protection advises conservative trailing stops.")

        return RiskGuardCheckResult(
            is_approved=True,
            rejection_code=None,
            reason="All portfolio risk, daily drawdown, sector concentration, and cash reservation constraints satisfied.",
            risk_warnings=warnings,
            adjusted_quantity=final_qty,
            allowed_risk_rupees=round(final_qty * risk_dist, 2),
            current_daily_loss=current_daily_loss,
            current_open_positions_count=len(active),
            sector_positions_count=sector_active
        )
