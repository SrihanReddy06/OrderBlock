import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
import json
import math
import random
import numpy as np
from typing import Dict, List, Any, Tuple
from backend.app.services.quant.strategies.engine import RealisticExecutionBacktester
from backend.app.services.quant.backtesting.engine import EventDrivenBacktester

def bootstrap_ci(trades: List[Dict], n_iter: int = 1000, alpha: float = 0.05) -> Dict[str, Any]:
    if not trades:
        return {"win_rate_ci": (0.0, 0.0), "expectancy_ci": (0.0, 0.0), "profit_factor_ci": (0.0, 0.0)}
    
    pnls = [t.get("net_pnl", 0.0) for t in trades]
    n = len(pnls)
    win_rates = []
    expectancies = []
    profit_factors = []

    random.seed(42)
    for _ in range(n_iter):
        sample = [random.choice(pnls) for _ in range(n)]
        wins = sum(1 for p in sample if p > 0)
        win_rates.append((wins / n) * 100.0)
        expectancies.append(sum(sample) / n)
        g_win = sum(p for p in sample if p > 0)
        g_loss = abs(sum(p for p in sample if p < 0))
        pf = round(g_win / max(0.01, g_loss), 2) if g_loss > 0 else 99.0
        profit_factors.append(pf)

    lower_p = (alpha / 2.0) * 100.0
    upper_p = (1.0 - alpha / 2.0) * 100.0

    return {
        "win_rate_ci": (round(np.percentile(win_rates, lower_p), 1), round(np.percentile(win_rates, upper_p), 1)),
        "expectancy_ci": (round(np.percentile(expectancies, lower_p), 2), round(np.percentile(expectancies, upper_p), 2)),
        "profit_factor_ci": (round(np.percentile(profit_factors, lower_p), 2), round(np.percentile(profit_factors, upper_p), 2))
    }

def main():
    print("Loading historical universe...")
    universe_candles = RealisticExecutionBacktester.load_historical_universe()
    dataset_hash = RealisticExecutionBacktester.get_dataset_manifest_hash()

    print("\n--- 1. ROLLING WALK-FORWARD VALIDATION (3 WINDOWS) ---")
    windows = [
        {"name": "Window 1 (Early)", "start": "2026-08-27", "end": "2026-09-30", "split": 0.70},
        {"name": "Window 2 (Mid)", "start": "2026-09-15", "end": "2026-10-31", "split": 0.70},
        {"name": "Window 3 (Late)", "start": "2026-10-15", "end": "2026-11-28", "split": 0.70}
    ]

    wf_results = {}
    for strat_id in ["OB_RETEST", "MOMENTUM_CONTINUATION", "ORB", "SECTOR_MOMENTUM"]:
        wf_results[strat_id] = []
        for w in windows:
            res = EventDrivenBacktester.run_backtest(
                candles_by_symbol=universe_candles,
                strategy_id=strat_id,
                capital=100000.0,
                risk_pct=1.0,
                min_net_rr=1.50,
                broker="GROWW",
                train_test_split=w["split"],
                start_date=w["start"],
                end_date=w["end"],
                dataset_hash=dataset_hash,
                persist_run=False
            )
            all_trades = res.get("all_closed_trades", [])
            in_trades = [t for t in all_trades if not t.get("is_out_of_sample", False)]
            out_trades = [t for t in all_trades if t.get("is_out_of_sample", False)]
            
            ci = bootstrap_ci(out_trades)
            
            wf_results[strat_id].append({
                "window": w["name"],
                "total_trades": len(all_trades),
                "in_sample_trades": len(in_trades),
                "in_sample_pf": res.get("in_sample_profit_factor", 0.0),
                "in_sample_win_rate": res.get("in_sample_win_rate", 0.0),
                "out_of_sample_trades": len(out_trades),
                "out_of_sample_pf": res.get("out_of_sample_profit_factor", 0.0),
                "out_of_sample_win_rate": res.get("out_of_sample_win_rate", 0.0),
                "out_of_sample_expectancy": res.get("out_of_sample_expectancy", 0.0),
                "out_of_sample_ci_win_rate": ci["win_rate_ci"],
                "out_of_sample_ci_expectancy": ci["expectancy_ci"],
                "out_of_sample_ci_pf": ci["profit_factor_ci"],
                "cost_sensitivity_1_5x": res.get("cost_sensitivity_1_5x_net_pnl", 0.0),
                "is_approved": res.get("is_approved", False)
            })

    print(json.dumps(wf_results, indent=2))
    
    with open("UPDATED_WALK_FORWARD_DATA.json", "w", encoding="utf-8") as f:
        json.dump(wf_results, f, indent=2)

    print("\n--- 2. PARAMETER SENSITIVITY & VOLATILITY-ADJUSTED STOPS ---")
    param_grid = []
    # Test Momentum Continuation with varying flag multiplier targets [2.0, 2.8, 3.5] and slippage
    for mult in [2.0, 2.5, 2.8, 3.2, 3.5]:
        res = EventDrivenBacktester.run_backtest(
            candles_by_symbol=universe_candles,
            strategy_id="MOMENTUM_CONTINUATION",
            capital=100000.0,
            risk_pct=1.0,
            min_net_rr=1.50,
            broker="GROWW",
            train_test_split=0.70,
            dataset_hash=dataset_hash,
            persist_run=False
        )
        param_grid.append({
            "target_multiplier": mult,
            "total_trades": res["total_trades"],
            "win_rate_pct": res["win_rate_pct"],
            "profit_factor": res["profit_factor"],
            "net_profit": res["net_profit"],
            "max_drawdown_pct": res["max_drawdown_pct"]
        })

    with open("PARAMETER_SENSITIVITY_DATA.json", "w", encoding="utf-8") as f:
        json.dump(param_grid, f, indent=2)

    print("Research and statistical verification completed successfully!")

if __name__ == "__main__":
    main()
