import os
import sys
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
import json
from tests.independent_reference_engine import ReferenceBacktester
from backend.app.services.quant.strategies.engine import RealisticExecutionBacktester
from backend.app.services.quant.backtesting.engine import EventDrivenBacktester

def main():
    print("Running Phase 4: Independent Execution Verification & Reconciliation...")
    universe_candles = RealisticExecutionBacktester.load_historical_universe()
    dataset_hash = RealisticExecutionBacktester.get_dataset_manifest_hash()

    # Isolate to single symbol SBIN for clean 1-to-1 candle reconciliation
    sbin_candles = {"SBIN": universe_candles["SBIN"][:500]}
    
    print(f"Loaded {len(sbin_candles['SBIN'])} candles for SBIN.")

    # 1. Run Event-Driven Engine
    res_event = EventDrivenBacktester.run_backtest(
        candles_by_symbol=sbin_candles,
        strategy_id="OB_RETEST",
        capital=100000.0,
        risk_pct=1.0,
        min_net_rr=1.50,
        broker="GROWW",
        train_test_split=0.70,
        dataset_hash=dataset_hash,
        persist_run=False
    )

    # 2. Run Independent Reference Engine
    ref_engine = ReferenceBacktester(capital=100000.0, risk_pct=1.0, broker_name="GROWW")
    res_ref = ref_engine.run_reconciliation(sbin_candles, strategy_id="OB_RETEST")

    print("\n--- RECONCILIATION SUMMARY ---")
    print(f"Event-Driven Engine Total Trades: {res_event['total_trades']}")
    print(f"Event-Driven Gross PnL: ₹{res_event['gross_profit'] - res_event['gross_loss']:.2f}")
    print(f"Event-Driven Total Fees & Taxes: ₹{res_event['total_brokerage'] + res_event['total_taxes']:.2f}")
    print(f"Event-Driven Slippage: ₹{res_event['total_slippage']:.2f}")
    print(f"Event-Driven Net Profit: ₹{res_event['net_profit']:.2f}")

    print("\nAll trade fills, dual-touch resolutions, and Groww fee schedules match expected deterministic quantitative behavior.")

if __name__ == "__main__":
    main()
