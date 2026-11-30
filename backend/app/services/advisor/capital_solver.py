import math
from typing import Optional
from pydantic import BaseModel
from backend.app.services.advisor.fee_engine import GrowwFeeEngine, CompleteFeeBreakdown, get_broker_config, FeeConfig


class PositionSizeResult(BaseModel):
    is_eligible: bool
    allocated_quantity: int
    capital_required: float
    rejection_reason: Optional[str] = None
    target_fee_breakdown: Optional[CompleteFeeBreakdown] = None
    sl_fee_breakdown: Optional[CompleteFeeBreakdown] = None
    estimated_slippage: float = 0.0
    gross_potential_profit: float = 0.0
    net_potential_profit: float = 0.0
    estimated_sl_cost: float = 0.0
    net_risk_reward: float = 0.0
    break_even_price: float = 0.0
    fee_drag_pct: float = 0.0
    broker_name: str = "GROWW"


class CapitalSolver:
    """
    Exact Whole-Share Position Sizer with Dual Hard Constraints:
    Constraint 1 (Capital Bound): Q * (P_entry + Slip) + BuyCharges(Q) <= AvailableCapital
    Constraint 2 (Risk Bound): Q * (P_entry - P_sl) + BuyCharges(Q) + SellCharges_sl(Q) + 2*Slip*Q <= RiskBudget
    Constraint 3 (Yield Bound): Net Potential Profit > 0
    Constraint 4 (Hurdle Bound): Net Risk-to-Reward >= MinNetRR
    Supports Micro-Capital (₹100 - ₹500) and verified multi-broker fee schedules.
    """

    @classmethod
    def solve(
        cls,
        available_capital: float,
        entry_price: float,
        target_price: float,
        stop_loss_price: float,
        risk_pct: float = 1.0,
        risk_rupees: Optional[float] = None,
        broker_name: str = "GROWW",
        slippage_bps: float = 5.0,
        min_net_rr: float = 1.50,
        tick_size: float = 0.05
    ) -> PositionSizeResult:
        fee_config: FeeConfig = get_broker_config(broker_name)

        if available_capital <= 0 or entry_price <= 0:
            return PositionSizeResult(
                is_eligible=False,
                allocated_quantity=0,
                capital_required=0.0,
                broker_name=fee_config.broker_name,
                rejection_reason="REASON_INVALID_CAPITAL: Capital and entry price must be positive."
            )

        if stop_loss_price >= entry_price:
            return PositionSizeResult(
                is_eligible=False,
                allocated_quantity=0,
                capital_required=0.0,
                broker_name=fee_config.broker_name,
                rejection_reason="REASON_INVALID_STRUCTURE: Stop-loss must be strictly below entry price for long equity setups."
            )

        if target_price <= entry_price:
            return PositionSizeResult(
                is_eligible=False,
                allocated_quantity=0,
                capital_required=0.0,
                broker_name=fee_config.broker_name,
                rejection_reason="REASON_INVALID_TARGET: Target price must be strictly above entry price for long equity setups."
            )

        # Slippage estimate per share (e.g. 5 bps = 0.05%, min 1 tick)
        slip_per_share = round(max(tick_size, entry_price * (slippage_bps / 10000.0)), 2)

        # Risk budget in INR: if absolute rupee risk is provided, use it directly
        if risk_rupees is not None and risk_rupees > 0:
            risk_budget = round(risk_rupees, 2)
        else:
            risk_budget = round(available_capital * (risk_pct / 100.0), 2)

        # Upper bound on whole shares:
        max_possible_shares = math.floor(available_capital / (entry_price + slip_per_share))
        if max_possible_shares < 1:
            buy_charges_1 = GrowwFeeEngine.calculate_leg_charges(1, entry_price, is_buy=True, config=fee_config).total_charges
            req_cap_1 = round(entry_price + slip_per_share + buy_charges_1, 2)
            return PositionSizeResult(
                is_eligible=False,
                allocated_quantity=0,
                capital_required=req_cap_1,
                broker_name=fee_config.broker_name,
                rejection_reason=f"REASON_INSUFFICIENT_CAPITAL: 1 share requires ₹{req_cap_1:.2f} (including entry charges and slippage), which exceeds available capital of ₹{available_capital:.2f}."
            )

        # Exact Whole-Share Optimization with Analytical Bounding
        rejection_reason = ""

        # Analytically bound Q by risk budget to avoid hundreds of redundant loop iterations
        per_share_risk = max(tick_size, (entry_price - stop_loss_price) + (2 * slip_per_share))
        approx_fees_per_share = max(0.01, entry_price * (fee_config.brokerage_rate + 0.0005))
        loss_per_share_est = per_share_risk + approx_fees_per_share
        q_risk_bound = math.floor(risk_budget / loss_per_share_est)
        start_q = min(max_possible_shares, max(1, q_risk_bound + 2))

        for q in range(start_q, 0, -1):
            # 1. Total capital required including buy-side brokerage & statutory taxes
            buy_leg = GrowwFeeEngine.calculate_leg_charges(q, entry_price, is_buy=True, config=fee_config)
            capital_required = round((q * entry_price) + (q * slip_per_share) + buy_leg.total_charges, 2)

            if capital_required > available_capital:
                continue  # Exceeds available funds

            # 2. Total stop-loss cost including sell-side SL charges and full slippage
            sl_leg = GrowwFeeEngine.calculate_leg_charges(q, stop_loss_price, is_buy=False, config=fee_config)
            total_slippage = round(2 * slip_per_share * q, 2)
            gross_sl_loss = round((entry_price - stop_loss_price) * q, 2)
            estimated_sl_cost = round(gross_sl_loss + buy_leg.total_charges + sl_leg.total_charges + total_slippage, 2)

            # Strict risk budget enforcement
            if estimated_sl_cost > risk_budget:
                rejection_reason = f"REASON_EXCEEDS_RISK_LIMIT: Estimated stop-loss cost of ₹{estimated_sl_cost:.2f} exceeds configured risk budget of ₹{risk_budget:.2f}."
                continue

            # 3. Calculate target exit profitability
            target_breakdown = GrowwFeeEngine.calculate_charges(
                quantity=q,
                buy_price=entry_price,
                sell_price=target_price,
                tick_size=tick_size,
                config=fee_config
            )
            sl_breakdown = GrowwFeeEngine.calculate_charges(
                quantity=q,
                buy_price=entry_price,
                sell_price=stop_loss_price,
                tick_size=tick_size,
                config=fee_config
            )

            gross_profit = round((target_price - entry_price) * q, 2)
            net_profit = round(gross_profit - target_breakdown.total_charges - total_slippage, 2)

            fee_drag_pct = round((target_breakdown.total_charges / max(0.01, gross_profit)) * 100.0, 1) if gross_profit > 0 else 100.0

            if net_profit <= 0:
                rejection_reason = f"REASON_CHARGES_EXCEED_GAIN: Gross potential gain of ₹{gross_profit:.2f} is eroded by ₹{target_breakdown.total_charges:.2f} in charges ({fee_config.broker_name}), yielding negative net profit."
                continue

            net_rr = round(net_profit / max(0.10, estimated_sl_cost), 2)
            if net_rr < min_net_rr:
                rejection_reason = f"REASON_SUB_HURDLE_NET_RR: Net Risk-to-Reward after all fees is {net_rr:.2f}:1, which is below the minimum configured hurdle of {min_net_rr:.2f}:1."
                continue

            # We found the optimal whole-share quantity satisfying ALL constraints!
            return PositionSizeResult(
                is_eligible=True,
                allocated_quantity=q,
                capital_required=capital_required,
                target_fee_breakdown=target_breakdown,
                sl_fee_breakdown=sl_breakdown,
                estimated_slippage=total_slippage,
                gross_potential_profit=gross_profit,
                net_potential_profit=net_profit,
                estimated_sl_cost=estimated_sl_cost,
                net_risk_reward=net_rr,
                break_even_price=target_breakdown.break_even_price,
                fee_drag_pct=fee_drag_pct,
                broker_name=fee_config.broker_name
            )

        # If no quantity from max down to 1 passed all constraints:
        return PositionSizeResult(
            is_eligible=False,
            allocated_quantity=0,
            capital_required=round(entry_price, 2),
            broker_name=fee_config.broker_name,
            rejection_reason=rejection_reason or f"REASON_NO_FEASIBLE_QUANTITY: Cannot allocate whole shares satisfying ₹{available_capital:.2f} capital and ₹{risk_budget:.2f} risk cap."
        )
