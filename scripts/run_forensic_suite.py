import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
import csv
import json
import numpy as np
from typing import Dict, List, Any
from backend.app.services.quant.strategies.engine import RealisticExecutionBacktester
from backend.app.services.quant.backtesting.engine import EventDrivenBacktester

STRATEGIES = [
    "OB_RETEST",
    "ORB",
    "VWAP_PULLBACK",
    "SECTOR_MOMENTUM",
    "LIQUIDITY_SWEEP",
    "MOMENTUM_CONTINUATION"
]

CAPITAL_TIERS = [1000.0, 5000.0, 10000.0, 50000.0, 100000.0, 500000.0]

COST_MODES = [
    {"name": "ZERO_COST", "zero_cost_mode": True, "brokerage_only_mode": False, "slippage_only_mode": False, "spread_only_mode": False, "slippage_multiplier": 0.0, "cost_multiplier": 0.0},
    {"name": "BROKERAGE_AND_TAXES_ONLY", "zero_cost_mode": False, "brokerage_only_mode": True, "slippage_only_mode": False, "spread_only_mode": False, "slippage_multiplier": 0.0, "cost_multiplier": 1.0},
    {"name": "SLIPPAGE_ONLY", "zero_cost_mode": False, "brokerage_only_mode": False, "slippage_only_mode": True, "spread_only_mode": False, "slippage_multiplier": 1.0, "cost_multiplier": 0.0},
    {"name": "SPREAD_ONLY", "zero_cost_mode": False, "brokerage_only_mode": False, "slippage_only_mode": False, "spread_only_mode": True, "slippage_multiplier": 1.0, "cost_multiplier": 0.0},
    {"name": "FULL_REALISTIC_COSTS", "zero_cost_mode": False, "brokerage_only_mode": False, "slippage_only_mode": False, "spread_only_mode": False, "slippage_multiplier": 1.0, "cost_multiplier": 1.0},
    {"name": "INCREASED_FRICTION_1_5X", "zero_cost_mode": False, "brokerage_only_mode": False, "slippage_only_mode": False, "spread_only_mode": False, "slippage_multiplier": 1.5, "cost_multiplier": 1.5}
]

def main():
    print("Loading historical universe candles...")
    universe_candles = RealisticExecutionBacktester.load_historical_universe()
    dataset_hash = RealisticExecutionBacktester.get_dataset_manifest_hash()
    print(f"Loaded {len(universe_candles)} symbols. Dataset hash: {dataset_hash[:12]}")

    gross_net_rows = []
    cost_attr_rows = []
    trade_forensics_rows = []

    print("\n--- PHASE 2: CONTROLLED DIAGNOSTIC BACKTESTS ACROSS MODES & CAPITALS ---")

    for strat_id in STRATEGIES:
        print(f"\nProcessing Strategy: {strat_id}")
        for mode in COST_MODES:
            mode_name = mode["name"]
            for cap in CAPITAL_TIERS:
                res = EventDrivenBacktester.run_backtest(
                    candles_by_symbol=universe_candles,
                    strategy_id=strat_id,
                    capital=cap,
                    risk_pct=1.0,
                    min_net_rr=1.50,
                    broker="GROWW",
                    train_test_split=0.70,
                    slippage_multiplier=mode["slippage_multiplier"],
                    zero_cost_mode=mode["zero_cost_mode"],
                    brokerage_only_mode=mode["brokerage_only_mode"],
                    slippage_only_mode=mode["slippage_only_mode"],
                    spread_only_mode=mode["spread_only_mode"],
                    cost_multiplier=mode["cost_multiplier"],
                    dataset_hash=dataset_hash,
                    persist_run=False
                )

                trades = res.get("all_closed_trades", [])
                total_trades = res["total_trades"]
                gross_profit = res["gross_profit"]
                gross_loss = res["gross_loss"]
                net_pnl = res["net_profit"]
                win_rate = res["win_rate_pct"]
                pf = res["profit_factor"]
                brokerage = res["total_brokerage"]
                taxes = res["total_taxes"]
                slippage = res["total_slippage"]
                total_friction = res["total_charges_and_slippage"]

                # Calculate gross win rate (based on gross_pnl > 0)
                gross_wins = sum(1 for t in trades if t.get("gross_pnl", 0) > 0)
                gross_win_rate = round((gross_wins / max(1, total_trades)) * 100.0, 2)
                gross_pnl_sum = round(sum(t.get("gross_pnl", 0) for t in trades), 2)
                gross_pf = round(gross_profit / max(0.01, gross_loss), 2) if gross_loss > 0 else (99.0 if gross_profit > 0 else 0.0)

                # Record gross vs net
                gross_net_rows.append({
                    "strategy_id": strat_id,
                    "cost_mode": mode_name,
                    "capital": cap,
                    "total_trades": total_trades,
                    "gross_wins": gross_wins,
                    "gross_win_rate_pct": gross_win_rate,
                    "gross_profit": gross_profit,
                    "gross_loss": gross_loss,
                    "gross_net_pnl": gross_pnl_sum,
                    "gross_profit_factor": gross_pf,
                    "net_wins": res["winning_trades"],
                    "net_win_rate_pct": win_rate,
                    "net_profit": net_pnl,
                    "net_profit_factor": pf,
                    "net_expectancy_per_trade": res["net_expectancy_per_trade"],
                    "max_drawdown_pct": res["max_drawdown_pct"]
                })

                # Record cost attribution
                cost_attr_rows.append({
                    "strategy_id": strat_id,
                    "cost_mode": mode_name,
                    "capital": cap,
                    "total_trades": total_trades,
                    "gross_pnl": gross_pnl_sum,
                    "brokerage": brokerage,
                    "statutory_taxes": taxes,
                    "slippage": slippage,
                    "total_friction": total_friction,
                    "net_pnl": net_pnl,
                    "friction_pct_of_gross_profit": round((total_friction / max(1.0, gross_profit)) * 100.0, 2) if gross_profit > 0 else 999.0,
                    "average_friction_per_trade": round(total_friction / max(1, total_trades), 2)
                })

                # If full realistic mode at ₹100,000 capital, capture trade-level forensics
                if mode_name == "FULL_REALISTIC_COSTS" and cap == 100000.0:
                    for t in trades:
                        trade_forensics_rows.append({
                            "trade_id": t.get("trade_id", ""),
                            "strategy_id": strat_id,
                            "symbol": t.get("symbol", ""),
                            "session_date": t.get("session_date", ""),
                            "signal_timestamp": t.get("signal_time", t.get("entry_time", "")),
                            "entry_timestamp": t.get("entry_time", ""),
                            "expected_entry": t.get("expected_entry", t.get("entry_price", 0.0)),
                            "actual_fill_price": t.get("entry_price", 0.0),
                            "target_price": t.get("target_price", 0.0),
                            "stop_loss_price": t.get("stop_loss_price", 0.0),
                            "target_distance": t.get("target_distance", 0.0),
                            "stop_loss_distance": t.get("stop_loss_distance", 0.0),
                            "mfe": t.get("mfe", 0.0),
                            "mae": t.get("mae", 0.0),
                            "mfe_pct": t.get("mfe_pct", 0.0),
                            "mae_pct": t.get("mae_pct", 0.0),
                            "exit_timestamp": t.get("exit_time", ""),
                            "exit_price": t.get("exit_price", 0.0),
                            "exit_reason": t.get("exit_reason", ""),
                            "holding_bars": t.get("holding_bars", 0),
                            "holding_duration_mins": t.get("holding_duration_mins", 0),
                            "quantity": t.get("quantity", 0),
                            "gross_pnl": t.get("gross_pnl", 0.0),
                            "brokerage": t.get("brokerage", 0.0),
                            "statutory_taxes": t.get("statutory_taxes", 0.0),
                            "slippage_cost": t.get("slippage_cost", 0.0),
                            "net_pnl": t.get("net_pnl", 0.0),
                            "market_regime": t.get("market_regime", "UNKNOWN"),
                            "is_out_of_sample": t.get("is_out_of_sample", False)
                        })

    # Save CSVs
    print("\nWriting deliverables...")
    with open("GROSS_VS_NET_PROFITABILITY.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(gross_net_rows[0].keys()))
        writer.writeheader()
        writer.writerows(gross_net_rows)
    print(f"Generated GROSS_VS_NET_PROFITABILITY.csv ({len(gross_net_rows)} rows)")

    with open("TRANSACTION_COST_ATTRIBUTION.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(cost_attr_rows[0].keys()))
        writer.writeheader()
        writer.writerows(cost_attr_rows)
    print(f"Generated TRANSACTION_COST_ATTRIBUTION.csv ({len(cost_attr_rows)} rows)")

    if trade_forensics_rows:
        with open("TRADE_LEVEL_FORENSICS.csv", "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=list(trade_forensics_rows[0].keys()))
            writer.writeheader()
            writer.writerows(trade_forensics_rows)
        print(f"Generated TRADE_LEVEL_FORENSICS.csv ({len(trade_forensics_rows)} rows)")

    print("\nAll diagnostics completed successfully!")

if __name__ == "__main__":
    main()
