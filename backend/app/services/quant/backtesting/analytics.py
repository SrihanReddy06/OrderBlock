import math
from typing import Dict, List, Optional, Tuple, Any
from pydantic import BaseModel, Field


class PerformanceMetrics(BaseModel):
    total_trades: int
    winning_trades: int
    losing_trades: int
    win_rate_pct: float
    confidence_interval_95: str
    gross_profit: float
    gross_loss: float
    total_brokerage: float
    total_taxes: float
    total_slippage: float
    total_charges_and_slippage: float
    net_profit: float
    net_roi_pct: float
    profit_factor: float
    net_expectancy_per_trade: float
    average_net_win: float
    average_net_loss: float
    max_drawdown_pct: float
    max_drawdown_rupees: float
    consecutive_losses_max: int
    capital_utilization_pct: float
    sharpe_ratio: float
    sortino_ratio: float
    calmar_ratio: float
    # In-sample vs Out-of-sample
    in_sample_trades_count: int
    in_sample_win_rate: float
    in_sample_profit_factor: float
    out_of_sample_trades_count: int
    out_of_sample_win_rate: float
    out_of_sample_profit_factor: float
    out_of_sample_expectancy: float
    cost_sensitivity_1_5x_net_pnl: float


class PerformanceAnalyzer:
    """
    Performance Analytics Engine:
    Calculates authentic, mark-to-market performance statistics, Wilson 95% confidence intervals,
    risk-adjusted metrics (Sharpe, Sortino, Calmar), and walk-forward out-of-sample splits.
    """

    @classmethod
    def calculate_wilson_ci(cls, wins: int, total: int, z: float = 1.96) -> Tuple[float, float]:
        """Wilson score 95% confidence interval for win rate"""
        if total <= 0:
            return 0.0, 0.0
        p = wins / total
        denom = 1.0 + (z**2) / total
        center = (p + (z**2) / (2 * total)) / denom
        half_width = (z * math.sqrt((p * (1 - p) / total) + (z**2) / (4 * (total**2)))) / denom
        lower = max(0.0, center - half_width) * 100.0
        upper = min(1.0, center + half_width) * 100.0
        return round(lower, 1), round(upper, 1)

    @classmethod
    def analyze(
        cls,
        closed_trades: List[Dict],
        equity_curve: List[Dict],
        initial_capital: float = 1000.0
    ) -> PerformanceMetrics:
        total_trades = len(closed_trades)
        if total_trades == 0:
            return PerformanceMetrics(
                total_trades=0,
                winning_trades=0,
                losing_trades=0,
                win_rate_pct=0.0,
                confidence_interval_95="0.0% [0.0% - 0.0%]",
                gross_profit=0.0,
                gross_loss=0.0,
                total_brokerage=0.0,
                total_taxes=0.0,
                total_slippage=0.0,
                total_charges_and_slippage=0.0,
                net_profit=0.0,
                net_roi_pct=0.0,
                profit_factor=0.0,
                net_expectancy_per_trade=0.0,
                average_net_win=0.0,
                average_net_loss=0.0,
                max_drawdown_pct=0.0,
                max_drawdown_rupees=0.0,
                consecutive_losses_max=0,
                capital_utilization_pct=0.0,
                sharpe_ratio=0.0,
                sortino_ratio=0.0,
                calmar_ratio=0.0,
                in_sample_trades_count=0,
                in_sample_win_rate=0.0,
                in_sample_profit_factor=0.0,
                out_of_sample_trades_count=0,
                out_of_sample_win_rate=0.0,
                out_of_sample_profit_factor=0.0,
                out_of_sample_expectancy=0.0,
                cost_sensitivity_1_5x_net_pnl=0.0
            )

        wins = [t for t in closed_trades if t["net_pnl"] > 0]
        losses = [t for t in closed_trades if t["net_pnl"] <= 0]
        win_rate = round((len(wins) / total_trades) * 100.0, 1)

        ci_low, ci_high = cls.calculate_wilson_ci(len(wins), total_trades)
        ci_str = f"{win_rate}% [{ci_low}% - {ci_high}%]"

        tot_gross_profit = round(sum(t["gross_pnl"] for t in wins), 2)
        tot_gross_loss = round(abs(sum(t["gross_pnl"] for t in losses)), 2)
        tot_brokerage = round(sum(t["brokerage"] for t in closed_trades), 2)
        tot_taxes = round(sum(t["statutory_taxes"] for t in closed_trades), 2)
        tot_slippage = round(sum(t["slippage_cost"] for t in closed_trades), 2)
        tot_charges = round(tot_brokerage + tot_taxes, 2)
        tot_net_pnl = round(sum(t["net_pnl"] for t in closed_trades), 2)
        net_roi = round((tot_net_pnl / initial_capital) * 100.0, 2)

        # Net profit factor: Gross Profit / (Gross Loss + Fees)
        profit_factor = round(tot_gross_profit / max(1.0, tot_gross_loss + tot_charges), 2)
        expectancy = round(tot_net_pnl / total_trades, 2)
        avg_win = round(tot_gross_profit / max(1, len(wins)), 2)
        avg_loss = round(tot_gross_loss / max(1, len(losses)), 2)

        # Drawdown from equity curve
        max_dd_pct = 0.0
        max_dd_rupees = 0.0
        if equity_curve:
            max_dd_pct = max(pt.get("drawdown_pct", 0.0) for pt in equity_curve)
            peak = initial_capital
            for pt in equity_curve:
                eq = pt.get("total_equity", initial_capital)
                if eq > peak:
                    peak = eq
                dd_r = peak - eq
                if dd_r > max_dd_rupees:
                    max_dd_rupees = dd_r

        # Consecutive losses
        consec = 0
        max_consec = 0
        for t in closed_trades:
            if t["net_pnl"] <= 0:
                consec += 1
                if consec > max_consec:
                    max_consec = consec
            else:
                consec = 0

        # Capital utilization
        avg_exp = 0.0
        if equity_curve:
            avg_exp = round(sum(pt.get("exposure_pct", 0.0) for pt in equity_curve) / len(equity_curve), 1)

        # Sharpe & Sortino Ratios from periodic returns
        sharpe = 0.0
        sortino = 0.0
        if len(equity_curve) >= 5:
            daily_returns = []
            for i in range(1, len(equity_curve)):
                prev_e = equity_curve[i-1]["total_equity"]
                curr_e = equity_curve[i]["total_equity"]
                if prev_e > 0:
                    daily_returns.append((curr_e - prev_e) / prev_e)

            if daily_returns:
                mean_r = sum(daily_returns) / len(daily_returns)
                var_r = sum((r - mean_r)**2 for r in daily_returns) / max(1, len(daily_returns) - 1)
                std_r = math.sqrt(var_r)
                if std_r > 0.0001:
                    sharpe = round((mean_r / std_r) * math.sqrt(252), 2)

                downside_returns = [r for r in daily_returns if r < 0]
                if downside_returns:
                    downside_var = sum(r**2 for r in downside_returns) / len(downside_returns)
                    downside_std = math.sqrt(downside_var)
                    if downside_std > 0.0001:
                        sortino = round((mean_r / downside_std) * math.sqrt(252), 2)

        # Calmar Ratio
        calmar = round(net_roi / max(1.0, max_dd_pct), 2) if max_dd_pct > 0 else 0.0

        # In-sample vs Out-of-sample breakdown
        in_sample_trades = [t for t in closed_trades if not t.get("is_out_of_sample", False)]
        out_of_sample_trades = [t for t in closed_trades if t.get("is_out_of_sample", False)]

        is_wins = [t for t in in_sample_trades if t["net_pnl"] > 0]
        is_losses = [t for t in in_sample_trades if t["net_pnl"] <= 0]
        is_wr = round((len(is_wins) / max(1, len(in_sample_trades))) * 100.0, 1)
        is_gp = sum(t["gross_pnl"] for t in is_wins)
        is_gl = abs(sum(t["gross_pnl"] for t in is_losses))
        is_fees = sum(t["brokerage"] + t["statutory_taxes"] for t in in_sample_trades)
        is_pf = round(is_gp / max(1.0, is_gl + is_fees), 2)

        oos_wins = [t for t in out_of_sample_trades if t["net_pnl"] > 0]
        oos_losses = [t for t in out_of_sample_trades if t["net_pnl"] <= 0]
        oos_wr = round((len(oos_wins) / max(1, len(out_of_sample_trades))) * 100.0, 1)
        oos_gp = sum(t["gross_pnl"] for t in oos_wins)
        oos_gl = abs(sum(t["gross_pnl"] for t in oos_losses))
        oos_fees = sum(t["brokerage"] + t["statutory_taxes"] for t in out_of_sample_trades)
        oos_pf = round(oos_gp / max(1.0, oos_gl + oos_fees), 2)
        oos_exp = round(sum(t["net_pnl"] for t in out_of_sample_trades) / max(1, len(out_of_sample_trades)), 2)

        # Cost sensitivity (1.5x execution charges & slippage)
        cost_sens_pnl = round(sum(t["gross_pnl"] - (1.5 * (t["brokerage"] + t["statutory_taxes"] + t["slippage_cost"])) for t in closed_trades), 2)

        return PerformanceMetrics(
            total_trades=total_trades,
            winning_trades=len(wins),
            losing_trades=len(losses),
            win_rate_pct=win_rate,
            confidence_interval_95=ci_str,
            gross_profit=tot_gross_profit,
            gross_loss=tot_gross_loss,
            total_brokerage=tot_brokerage,
            total_taxes=tot_taxes,
            total_slippage=tot_slippage,
            total_charges_and_slippage=round(tot_charges + tot_slippage, 2),
            net_profit=tot_net_pnl,
            net_roi_pct=net_roi,
            profit_factor=profit_factor,
            net_expectancy_per_trade=expectancy,
            average_net_win=avg_win,
            average_net_loss=avg_loss,
            max_drawdown_pct=round(max_dd_pct, 2),
            max_drawdown_rupees=round(max_dd_rupees, 2),
            consecutive_losses_max=max_consec,
            capital_utilization_pct=avg_exp,
            sharpe_ratio=sharpe,
            sortino_ratio=sortino,
            calmar_ratio=calmar,
            in_sample_trades_count=len(in_sample_trades),
            in_sample_win_rate=is_wr,
            in_sample_profit_factor=is_pf,
            out_of_sample_trades_count=len(out_of_sample_trades),
            out_of_sample_win_rate=oos_wr,
            out_of_sample_profit_factor=oos_pf,
            out_of_sample_expectancy=oos_exp,
            cost_sensitivity_1_5x_net_pnl=cost_sens_pnl
        )
