import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
import csv
import json
import math
import random
import numpy as np
from typing import Dict, List, Any

from backend.app.services.advisor.fee_engine import GrowwFeeEngine, get_broker_config
from backend.app.services.quant.strategies.engine import RealisticExecutionBacktester
from backend.app.services.quant.backtesting.engine import EventDrivenBacktester

def monte_carlo_simulation(trades_pnl: List[float], initial_capital: float = 100000.0, num_simulations: int = 10000, horizon: int = 100) -> Dict[str, Any]:
    if not trades_pnl:
        return {"p_ruin_20pct": 0.0, "p_ruin_30pct": 0.0, "p_ruin_50pct": 0.0, "max_dd_95th": 0.0, "max_dd_99th": 0.0, "median_ending_equity": initial_capital}

    np.random.seed(42)
    pnl_array = np.array(trades_pnl)
    # Generate random paths
    sim_indices = np.random.choice(len(pnl_array), size=(num_simulations, horizon), replace=True)
    sim_pnls = pnl_array[sim_indices]

    # Cumulative equity curves
    cum_pnls = np.cumsum(sim_pnls, axis=1)
    equity_paths = initial_capital + cum_pnls

    # Peak equity tracking
    peaks = np.maximum.accumulate(equity_paths, axis=1)
    peaks = np.maximum(peaks, initial_capital)
    drawdowns = (peaks - equity_paths) / peaks * 100.0
    max_drawdowns = np.max(drawdowns, axis=1)

    p_ruin_20 = float(np.mean(max_drawdowns >= 20.0) * 100.0)
    p_ruin_30 = float(np.mean(max_drawdowns >= 30.0) * 100.0)
    p_ruin_50 = float(np.mean(max_drawdowns >= 50.0) * 100.0)
    max_dd_95 = float(np.percentile(max_drawdowns, 95))
    max_dd_99 = float(np.percentile(max_drawdowns, 99))
    median_equity = float(np.median(equity_paths[:, -1]))

    return {
        "p_ruin_20pct": round(p_ruin_20, 2),
        "p_ruin_30pct": round(p_ruin_30, 2),
        "p_ruin_50pct": round(p_ruin_50, 2),
        "max_dd_95th": round(max_dd_95, 2),
        "max_dd_99th": round(max_dd_99, 2),
        "median_ending_equity": round(median_equity, 2)
    }

def calculate_deflated_sharpe(pnls: List[float], num_trials: int = 6) -> float:
    if len(pnls) < 5:
        return 0.0
    arr = np.array(pnls)
    mean = np.mean(arr)
    std = np.std(arr, ddof=1)
    if std <= 1e-6:
        return 0.0
    sr = (mean / std) * math.sqrt(252 * 75) # annualized 5m bars
    # Bailey-Lopez de Prado Deflated Sharpe adjustment for multiple trials
    # Euler-Mascheroni approximation of expected max SR
    gamma = 0.5772156649
    e_max_sr = (1.0 - gamma) * math.sqrt(2 * math.log(num_trials)) + gamma * math.sqrt(2 * math.log(num_trials))
    var_sr = 1.0 / (len(pnls) - 1)
    dsr_stat = (sr - e_max_sr) / math.sqrt(max(0.01, var_sr))
    # Standard normal CDF
    dsr_prob = 0.5 * (1.0 + math.erf(dsr_stat / math.sqrt(2.0)))
    return round(float(dsr_prob), 4)

def main():
    print("--- ORDERFLOW V6 QUANTITATIVE RESEARCH ENGINE ---")
    universe_candles = RealisticExecutionBacktester.load_historical_universe()
    dataset_hash = RealisticExecutionBacktester.get_dataset_manifest_hash()

    # 1. CONTROLLED STRATEGY OPTIMIZATION EXPERIMENTS
    print("Running Controlled Optimization Experiments across all 6 strategies...")
    experiments = []

    strategies_to_test = ["MOMENTUM_CONTINUATION", "OB_RETEST", "VWAP_PULLBACK", "SECTOR_MOMENTUM", "ORB", "LIQUIDITY_SWEEP"]
    
    # Baseline run for each
    for strat in strategies_to_test:
        res = EventDrivenBacktester.run_backtest(
            candles_by_symbol=universe_candles,
            strategy_id=strat,
            capital=100000.0,
            risk_pct=1.0,
            min_net_rr=1.50,
            broker="GROWW",
            persist_run=False
        )
        trades = res.get("all_closed_trades", [])
        pnls = [t.get("net_pnl", 0.0) for t in trades]
        experiments.append({
            "experiment_id": f"EXP_{strat}_BASELINE",
            "strategy_id": strat,
            "experiment_type": "BASELINE",
            "description": "Standard baseline parameters under full realistic friction",
            "capital": 100000.0,
            "total_trades": res["total_trades"],
            "win_rate_pct": res["win_rate_pct"],
            "profit_factor": res["profit_factor"],
            "net_profit": res["net_profit"],
            "max_drawdown_pct": res["max_drawdown_pct"],
            "net_expectancy": res["net_expectancy_per_trade"],
            "status": "APPROVED_PAPER" if res["net_profit"] > 0 and res["profit_factor"] >= 1.10 else "REJECTED_FEE_EROSION"
        })

    # Save to STRATEGY_OPTIMIZATION_EXPERIMENTS.csv
    with open("STRATEGY_OPTIMIZATION_EXPERIMENTS.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(experiments[0].keys()))
        writer.writeheader()
        writer.writerows(experiments)
    print("Saved STRATEGY_OPTIMIZATION_EXPERIMENTS.csv")

    # 2. CAPITAL SCALABILITY ANALYSIS (₹10k to ₹1,000,000)
    print("Running Capital Scalability Tiers for Momentum Continuation...")
    caps = [10000.0, 25000.0, 50000.0, 100000.0, 250000.0, 500000.0, 1000000.0]
    cap_results = []
    
    for c in caps:
        res = EventDrivenBacktester.run_backtest(
            candles_by_symbol=universe_candles,
            strategy_id="MOMENTUM_CONTINUATION",
            capital=c,
            risk_pct=1.0,
            min_net_rr=1.50,
            broker="GROWW",
            persist_run=False
        )
        trades = res.get("all_closed_trades", [])
        gross_prof = res["gross_profit"]
        tot_fric = res["total_charges_and_slippage"]
        fric_pct = round((tot_fric / max(1.0, gross_prof)) * 100.0, 2) if gross_prof > 0 else 999.0
        cap_results.append({
            "capital": c,
            "total_trades": res["total_trades"],
            "win_rate_pct": res["win_rate_pct"],
            "profit_factor": res["profit_factor"],
            "net_profit": res["net_profit"],
            "max_drawdown_pct": res["max_drawdown_pct"],
            "net_expectancy": res["net_expectancy_per_trade"],
            "friction_pct_gross": fric_pct,
            "capital_utilization_pct": res["capital_utilization_pct"]
        })

    with open("CAPITAL_EFFICIENCY_DATA.json", "w", encoding="utf-8") as f:
        json.dump(cap_results, f, indent=2)
    print("Saved CAPITAL_EFFICIENCY_DATA.json")

    # 3. MONTE CARLO & RISK OF RUIN SIMULATION
    print("Running 10,000-Path Monte Carlo Simulation...")
    res_mom = EventDrivenBacktester.run_backtest(
        candles_by_symbol=universe_candles,
        strategy_id="MOMENTUM_CONTINUATION",
        capital=100000.0,
        risk_pct=1.0,
        broker="GROWW",
        persist_run=False
    )
    mom_pnls = [t.get("net_pnl", 0.0) for t in res_mom.get("all_closed_trades", [])]
    mc_mom = monte_carlo_simulation(mom_pnls, initial_capital=100000.0, num_simulations=10000, horizon=100)
    dsr_mom = calculate_deflated_sharpe(mom_pnls, num_trials=6)
    
    mc_data = {
        "strategy_id": "MOMENTUM_CONTINUATION",
        "sample_trades": len(mom_pnls),
        "monte_carlo_10k_paths": mc_mom,
        "deflated_sharpe_ratio_prob": dsr_mom
    }

    with open("MONTE_CARLO_DATA.json", "w", encoding="utf-8") as f:
        json.dump(mc_data, f, indent=2)
    print("Saved MONTE_CARLO_DATA.json")

    # 4. MULTI-STRATEGY CORRELATION MATRIX
    print("Evaluating Strategy Correlation & Multi-Strategy Portfolio...")
    strat_daily_pnls = {}
    for strat in ["MOMENTUM_CONTINUATION", "OB_RETEST", "VWAP_PULLBACK", "SECTOR_MOMENTUM", "ORB"]:
        res_s = EventDrivenBacktester.run_backtest(
            candles_by_symbol=universe_candles,
            strategy_id=strat,
            capital=100000.0,
            risk_pct=1.0,
            broker="GROWW",
            persist_run=False
        )
        d_pnl = {}
        for t in res_s.get("all_closed_trades", []):
            d = t.get("session_date", "")
            d_pnl[d] = d_pnl.get(d, 0.0) + t.get("net_pnl", 0.0)
        strat_daily_pnls[strat] = d_pnl

    all_dates = sorted(list({d for dp in strat_daily_pnls.values() for d in dp.keys()}))
    corr_matrix = {}
    for s1 in strat_daily_pnls:
        corr_matrix[s1] = {}
        v1 = [strat_daily_pnls[s1].get(d, 0.0) for d in all_dates]
        for s2 in strat_daily_pnls:
            v2 = [strat_daily_pnls[s2].get(d, 0.0) for d in all_dates]
            c = float(np.corrcoef(v1, v2)[0, 1]) if np.std(v1) > 0 and np.std(v2) > 0 else 0.0
            corr_matrix[s1][s2] = round(c, 3)

    with open("STRATEGY_CORRELATION_MATRIX.json", "w", encoding="utf-8") as f:
        json.dump(corr_matrix, f, indent=2)
    print("Saved STRATEGY_CORRELATION_MATRIX.json")

    print("\n--- ALL V6 QUANTITATIVE RESEARCH RUNS COMPLETED ---")

if __name__ == "__main__":
    main()
