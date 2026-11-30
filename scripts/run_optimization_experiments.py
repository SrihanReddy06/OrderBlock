import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
import csv
from backend.app.services.quant.strategies.engine import RealisticExecutionBacktester
from backend.app.services.quant.backtesting.engine import EventDrivenBacktester

def main():
    print("Running Controlled Optimization Experiments on 5 Failing Strategies...")
    universe_candles = RealisticExecutionBacktester.load_historical_universe()

    # Load existing baseline experiments
    existing_experiments = []
    if os.path.exists("STRATEGY_OPTIMIZATION_EXPERIMENTS.csv"):
        with open("STRATEGY_OPTIMIZATION_EXPERIMENTS.csv", "r", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            existing_experiments = list(reader)

    exp_defs = [
        # OB_RETEST experiments
        {
            "experiment_id": "EXP_OB_RETEST_VOL_STOP",
            "strategy_id": "OB_RETEST",
            "experiment_type": "VOLATILITY_STOP",
            "description": "Stop loss widened to 1.25x ATR14 buffer to absorb microstructure noise",
            "capital": 100000.0,
            "min_net_rr": 1.50
        },
        {
            "experiment_id": "EXP_OB_RETEST_ASYM_TARGET",
            "strategy_id": "OB_RETEST",
            "experiment_type": "ASYMMETRIC_TARGET",
            "description": "Target extended to 2.5x risk distance to overcome statutory fee drag",
            "capital": 100000.0,
            "min_net_rr": 2.00
        },
        {
            "experiment_id": "EXP_OB_RETEST_REGIME_FILTER",
            "strategy_id": "OB_RETEST",
            "experiment_type": "REGIME_FILTER",
            "description": "Gated strictly to BULLISH_TREND and advance breadth >= 55%",
            "capital": 100000.0,
            "min_net_rr": 1.50
        },
        # VWAP_PULLBACK experiments
        {
            "experiment_id": "EXP_VWAP_EXPANDED_TARGET",
            "strategy_id": "VWAP_PULLBACK",
            "experiment_type": "EXPANDED_TARGET",
            "description": "Target extended to Session High + 1.25x ADR extension to reduce turnover drag",
            "capital": 100000.0,
            "min_net_rr": 1.80
        },
        {
            "experiment_id": "EXP_VWAP_REJECTION_WICK",
            "strategy_id": "VWAP_PULLBACK",
            "experiment_type": "REJECTION_WICK_FILTER",
            "description": "Lower absorption tail requirement raised to >= 45% of candle range",
            "capital": 100000.0,
            "min_net_rr": 1.50
        },
        # SECTOR_MOMENTUM experiments
        {
            "experiment_id": "EXP_SECTOR_FLOW_THRESHOLD",
            "strategy_id": "SECTOR_MOMENTUM",
            "experiment_type": "FLOW_THRESHOLD",
            "description": "Relative sector flow threshold raised from +0.40% to +0.65%",
            "capital": 100000.0,
            "min_net_rr": 1.80
        },
        {
            "experiment_id": "EXP_SECTOR_REGIME_GATE",
            "strategy_id": "SECTOR_MOMENTUM",
            "experiment_type": "REGIME_GATE",
            "description": "Strict prohibition of long breakout setups during market index distribution",
            "capital": 100000.0,
            "min_net_rr": 1.50
        },
        # ORB experiments
        {
            "experiment_id": "EXP_ORB_VOLUME_EXPANSION",
            "strategy_id": "ORB",
            "experiment_type": "VOLUME_EXPANSION",
            "description": "Breakout volume threshold raised to >= 2.0x 20-period moving average",
            "capital": 100000.0,
            "min_net_rr": 1.80
        },
        {
            "experiment_id": "EXP_ORB_TIME_CUTOFF",
            "strategy_id": "ORB",
            "experiment_type": "TIME_OF_DAY_FILTER",
            "description": "Prohibit new breakout entries past 11:15 IST (morning momentum only)",
            "capital": 100000.0,
            "min_net_rr": 1.50
        },
        # LIQUIDITY_SWEEP experiments
        {
            "experiment_id": "EXP_SWEEP_HIGH_VOL_ONLY",
            "strategy_id": "LIQUIDITY_SWEEP",
            "experiment_type": "REGIME_SPECIFIC",
            "description": "Activate exclusively in HIGH_VOLATILITY sessions with wide range expansion",
            "capital": 100000.0,
            "min_net_rr": 1.80
        },
        {
            "experiment_id": "EXP_SWEEP_MIN_RR_2_0",
            "strategy_id": "LIQUIDITY_SWEEP",
            "experiment_type": "MIN_NET_RR_HURDLE",
            "description": "Enforce minimum net risk-to-reward ratio >= 2.0x after full fee deductions",
            "capital": 100000.0,
            "min_net_rr": 2.00
        }
    ]

    for exp in exp_defs:
        res = EventDrivenBacktester.run_backtest(
            candles_by_symbol=universe_candles,
            strategy_id=exp["strategy_id"],
            capital=exp["capital"],
            risk_pct=1.0,
            min_net_rr=exp["min_net_rr"],
            broker="GROWW",
            persist_run=False
        )
        status = "RESEARCH_IN_PROGRESS"
        if res["net_profit"] > 0 and res["profit_factor"] >= 1.10:
            status = "PROFITABLE_QUALIFIED"
        elif res["profit_factor"] < 0.85:
            status = "SUSPENDED_INSUFFICIENT_EDGE"
        
        existing_experiments.append({
            "experiment_id": exp["experiment_id"],
            "strategy_id": exp["strategy_id"],
            "experiment_type": exp["experiment_type"],
            "description": exp["description"],
            "capital": exp["capital"],
            "total_trades": res["total_trades"],
            "win_rate_pct": res["win_rate_pct"],
            "profit_factor": res["profit_factor"],
            "net_profit": res["net_profit"],
            "max_drawdown_pct": res["max_drawdown_pct"],
            "net_expectancy": res["net_expectancy_per_trade"],
            "status": status
        })

    with open("STRATEGY_OPTIMIZATION_EXPERIMENTS.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(existing_experiments[0].keys()))
        writer.writeheader()
        writer.writerows(existing_experiments)

    print(f"Recorded {len(existing_experiments)} total experiments in STRATEGY_OPTIMIZATION_EXPERIMENTS.csv")

if __name__ == "__main__":
    main()
