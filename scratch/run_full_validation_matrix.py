"""
Comprehensive Quantitative Strategy Validation Runner.
Executes the full evaluation matrix across 6 strategies, 8 capital tiers, and 4 brokers
against 61,544 genuine historical NSE 5-minute candles.
Generates MICRO_CAPITAL_PROFITABILITY.csv and persists all runs in backend/data/backtests/.
"""

import os
import sys
import csv
import json

# Ensure project root is on sys.path
sys.path.insert(0, os.path.abspath("."))

from backend.app.services.quant.strategies.engine import RealisticExecutionBacktester, BacktestResult
from backend.app.services.quant.strategies.registry import STRATEGY_REGISTRY, StrategyLifecycleStatus

CAPITAL_TIERS = [100.0, 200.0, 500.0, 1000.0, 2000.0, 5000.0, 10000.0, 25000.0]
BROKERS = ["GROWW", "ZERODHA", "UPSTOX", "DHAN"]
STRATEGIES = ["OB_RETEST", "ORB", "VWAP_PULLBACK", "SECTOR_MOMENTUM", "LIQUIDITY_SWEEP", "MOMENTUM_CONTINUATION"]

CSV_OUTPUT_PATH = "MICRO_CAPITAL_PROFITABILITY.csv"


def run_matrix():
    print("=" * 80)
    print("ORDERFLOW V5: EXECUTING RIGOROUS QUANTITATIVE STRATEGY VALIDATION MATRIX")
    print(f"Strategies ({len(STRATEGIES)}): {', '.join(STRATEGIES)}")
    print(f"Capitals ({len(CAPITAL_TIERS)}): {', '.join(f'₹{int(c)}' for c in CAPITAL_TIERS)}")
    print(f"Brokers ({len(BROKERS)}): {', '.join(BROKERS)}")
    print("=" * 80)

    rows = []
    total_runs = len(STRATEGIES) * len(CAPITAL_TIERS) * len(BROKERS)
    current_run = 0

    # Ensure baseline evaluation for each strategy on default settings
    baseline_results = {}
    for s_id in STRATEGIES:
        print(f"\n[Baseline Validation] Evaluating {s_id} with Capital ₹2,000 on Groww...")
        res = RealisticExecutionBacktester.run_backtest(
            strategy_id=s_id,
            capital=2000.0,
            broker="GROWW",
            persist_run=True
        )
        baseline_results[s_id] = res
        print(f"  -> Trades: {res.total_trades} | WR: {res.win_rate_pct}% | PF: {res.profit_factor} | Net: ₹{res.net_profit} | Status: {res.lifecycle_status.value}")

    print("\n" + "=" * 80)
    print("RUNNING MULTI-CAPITAL & MULTI-BROKER MATRIX...")
    print("=" * 80)

    for cap in CAPITAL_TIERS:
        for b_name in BROKERS:
            for s_id in STRATEGIES:
                current_run += 1
                res: BacktestResult = RealisticExecutionBacktester.run_backtest(
                    strategy_id=s_id,
                    capital=cap,
                    broker=b_name,
                    persist_run=True
                )

                fee_drag = round(
                    (res.total_charges_and_slippage / max(1.0, res.gross_profit)) * 100.0, 1
                ) if res.gross_profit > 0 else 0.0

                verdict = "APPROVED" if res.is_approved else res.lifecycle_status.value
                rejection = "; ".join(res.rejection_reasons) if res.rejection_reasons else "Meets All Quantitative Hurdle Criteria"

                row = {
                    "strategy_id": s_id,
                    "capital_inr": int(cap),
                    "broker": b_name,
                    "total_trades": res.total_trades,
                    "winning_trades": res.winning_trades,
                    "losing_trades": res.losing_trades,
                    "win_rate_pct": res.win_rate_pct,
                    "confidence_interval_95": res.confidence_interval_95,
                    "profit_factor": res.profit_factor,
                    "net_expectancy_inr": res.net_expectancy_per_trade,
                    "gross_profit_inr": res.gross_profit,
                    "gross_loss_inr": res.gross_loss,
                    "total_brokerage_inr": res.total_brokerage,
                    "total_taxes_inr": res.total_taxes,
                    "total_slippage_inr": res.total_slippage,
                    "net_pnl_inr": res.net_profit,
                    "fee_drag_pct": fee_drag,
                    "max_drawdown_pct": res.max_drawdown_pct,
                    "consecutive_losses_max": res.consecutive_losses_max,
                    "in_sample_trades": res.in_sample_trades_count,
                    "in_sample_pf": res.in_sample_profit_factor,
                    "out_of_sample_trades": res.out_of_sample_trades_count,
                    "out_of_sample_pf": res.out_of_sample_profit_factor,
                    "out_of_sample_expectancy_inr": res.out_of_sample_expectancy,
                    "cost_sensitivity_1_5x_pnl_inr": res.cost_sensitivity_1_5x_net_pnl,
                    "approval_status": verdict,
                    "primary_rejection_reason": rejection,
                    "run_id": res.run_id,
                    "config_hash": res.config_hash[:16],
                    "dataset_hash": res.dataset_hash[:16]
                }
                rows.append(row)

                if current_run % 24 == 0 or current_run == total_runs:
                    print(f"Progress: {current_run}/{total_runs} ({(current_run/total_runs)*100:.1f}%) | Last: {s_id} @ ₹{int(cap)} [{b_name}] -> PnL: ₹{res.net_profit} ({verdict})")

    # Write to CSV
    fieldnames = list(rows[0].keys())
    with open(CSV_OUTPUT_PATH, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    print(f"\nMatrix backtesting complete! Output written to {CSV_OUTPUT_PATH} ({len(rows)} rows).")


if __name__ == "__main__":
    run_matrix()
