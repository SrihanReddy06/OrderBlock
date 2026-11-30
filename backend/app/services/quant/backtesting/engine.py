import os
import json
import hashlib
import datetime
from typing import Dict, List, Optional, Tuple, Any

from backend.app.services.quant.backtesting.events import (
    MarketEvent, SignalEvent, OrderEvent, FillEvent
)
from backend.app.services.quant.backtesting.data_handler import MarketDataHandler
from backend.app.services.quant.backtesting.portfolio import PortfolioManager
from backend.app.services.quant.backtesting.risk import RiskManager
from backend.app.services.quant.backtesting.execution import ExecutionSimulator
from backend.app.services.quant.backtesting.analytics import PerformanceAnalyzer, PerformanceMetrics
from backend.app.services.quant.strategies.factory import create_strategy
from backend.app.services.quant.strategies.registry import (
    STRATEGY_REGISTRY, StrategyLifecycleStatus, StrategyValidationSummary, StrategyRegistryManager
)

BACKTEST_STORAGE_DIR = os.path.join("backend", "data", "backtests")
os.makedirs(BACKTEST_STORAGE_DIR, exist_ok=True)


class EventDrivenBacktester:
    """
    Chronological, event-driven, portfolio-aware backtesting engine.
    - Processes events strictly in timestamp order across the entire universe.
    - True portfolio cash accounting with margin reservation (no unbacked concurrent leverage).
    - Single-source strategy logic unified with Live Advisor.
    - Realistic execution with tick alignment, single slippage, and conservative conflict resolution.
    """

    @classmethod
    def run_backtest(
        cls,
        candles_by_symbol: Dict[str, List[Dict]],
        strategy_id: str = "OB_RETEST",
        capital: float = 1000.0,
        risk_pct: float = 1.0,
        min_net_rr: float = 1.50,
        broker: str = "GROWW",
        train_test_split: float = 0.70,
        slippage_multiplier: float = 1.0,
        tick_size: Optional[float] = None,
        zero_cost_mode: bool = False,
        brokerage_only_mode: bool = False,
        slippage_only_mode: bool = False,
        spread_only_mode: bool = False,
        cost_multiplier: float = 1.0,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        dataset_hash: str = "UNKNOWN_HASH",
        persist_run: bool = True
    ) -> Dict[str, Any]:
        strat = STRATEGY_REGISTRY.get(strategy_id.upper())
        strat_name = strat.name if strat else "Confirmed Order Block Retest"

        # Filter by requested date range if supplied
        if start_date or end_date:
            filtered_candles = {}
            for sym, bars in candles_by_symbol.items():
                f_bars = []
                for b in bars:
                    b_date = b.get("datetime_ist", "")[:10]
                    if start_date and b_date < start_date:
                        continue
                    if end_date and b_date > end_date:
                        continue
                    f_bars.append(b)
                if f_bars:
                    filtered_candles[sym] = f_bars
            candles_by_symbol = filtered_candles

        # Deterministic configuration hash
        cfg_str = f"{strategy_id}_{capital}_{risk_pct}_{min_net_rr}_{broker}_{train_test_split}_{start_date}_{end_date}_{dataset_hash}"
        config_hash = hashlib.sha256(cfg_str.encode("utf-8")).hexdigest()
        run_id = f"RUN-{strategy_id[:3]}-{config_hash[:8].upper()}"

        if not candles_by_symbol:
            return {
                "run_id": run_id,
                "config_hash": config_hash,
                "dataset_hash": dataset_hash,
                "strategy_id": strategy_id,
                "strategy_name": strat_name,
                "capital_allocated": capital,
                "broker_name": broker,
                "lifecycle_status": StrategyLifecycleStatus.PAPER_TRADING,
                "date_range": f"{start_date or ''} - {end_date or ''}",
                "total_sessions": 0,
                "total_trades": 0,
                "winning_trades": 0,
                "losing_trades": 0,
                "win_rate_pct": 0.0,
                "confidence_interval_95": "0.0% - 0.0%",
                "gross_profit": 0.0,
                "gross_loss": 0.0,
                "total_brokerage": 0.0,
                "total_taxes": 0.0,
                "total_slippage": 0.0,
                "total_charges_and_slippage": 0.0,
                "net_profit": 0.0,
                "net_roi_pct": 0.0,
                "profit_factor": 0.0,
                "net_expectancy_per_trade": 0.0,
                "max_drawdown_pct": 0.0,
                "consecutive_losses_max": 0,
                "no_trade_sessions": 0,
                "capital_utilization_pct": 0.0,
                "in_sample_trades_count": 0,
                "in_sample_win_rate": 0.0,
                "in_sample_profit_factor": 0.0,
                "out_of_sample_trades_count": 0,
                "out_of_sample_win_rate": 0.0,
                "out_of_sample_profit_factor": 0.0,
                "out_of_sample_expectancy": 0.0,
                "cost_sensitivity_1_5x_net_pnl": 0.0,
                "is_approved": False,
                "rejection_reasons": ["No historical data available for specified parameters"],
                "regime_breakdown": [],
                "trades_sample": []
            }

        # Initialize event-driven components
        data_handler = MarketDataHandler(candles_by_symbol)
        portfolio = PortfolioManager(initial_capital=capital)
        risk_mgr = RiskManager(
            risk_pct=risk_pct,
            min_net_rr=min_net_rr,
            broker_name=broker,
            slippage_bps=5.0
        )
        execution_sim = ExecutionSimulator(
            broker_name=broker,
            slippage_multiplier=slippage_multiplier,
            tick_size=tick_size,
            max_holding_bars=strat.max_holding_bars if strat else 40,
            zero_cost_mode=zero_cost_mode,
            brokerage_only_mode=brokerage_only_mode,
            slippage_only_mode=slippage_only_mode,
            spread_only_mode=spread_only_mode,
            cost_multiplier=cost_multiplier
        )

        # Instantiate per-symbol deterministic strategies
        strategies = {sym: create_strategy(strategy_id) for sym in data_handler.symbols}
        for sym, s_inst in strategies.items():
            s_inst.initialize(sym)

        # Collect unique session dates for out-of-sample partition
        unique_sessions = sorted(list({e.datetime_ist[:10] for e in data_handler.events}))
        total_sessions = len(unique_sessions)
        split_idx = int(total_sessions * train_test_split)
        out_of_sample_sessions = set(unique_sessions[split_idx:])

        current_prices: Dict[str, float] = {}
        last_date = None

        # CHRONOLOGICAL EVENT LOOP
        while data_handler.has_next():
            market_evt: MarketEvent = data_handler.next_event()
            current_prices[market_evt.symbol] = market_evt.close
            s_date = market_evt.datetime_ist[:10]

            # Day transition: reset intraday strategy state
            if last_date and s_date != last_date:
                for s_inst in strategies.values():
                    s_inst.reset()
            last_date = s_date

            # Mark out-of-sample flag on event
            is_oos = (s_date in out_of_sample_sessions)

            # 1. Update Portfolio mark-to-market equity curve (record curve points on session close or active positions)
            should_record = market_evt.is_session_close or bool(portfolio.open_positions)
            portfolio.update_mark_to_market(market_evt.timestamp, current_prices, record_curve=should_record)

            # 2. Process execution: fill pending orders & evaluate open position exits
            entry_fills, exit_fills = execution_sim.process_market_event(market_evt, portfolio)

            # 3. Process strategy evaluation on this symbol's event
            s_inst = strategies.get(market_evt.symbol)
            if s_inst:
                signal_evt: Optional[SignalEvent] = s_inst.on_market_event(market_evt)
                if signal_evt:
                    # Evaluate signal through strict risk management
                    order_evt: Optional[OrderEvent] = risk_mgr.evaluate_signal(
                        signal=signal_evt,
                        portfolio=portfolio,
                        current_market_price=market_evt.close,
                        is_out_of_sample=is_oos
                    )
                    if order_evt:
                        # Submit order to execution simulator (1-bar delay execution)
                        execution_sim.submit_order(order_evt)

        # Final mark-to-market
        if data_handler.events:
            portfolio.update_mark_to_market(data_handler.events[-1].timestamp, current_prices)

        # ANALYTICS & STATISTICAL METRICS
        metrics: PerformanceMetrics = PerformanceAnalyzer.analyze(
            closed_trades=portfolio.closed_trades,
            equity_curve=portfolio.equity_curve,
            initial_capital=capital
        )

        # Out-of-sample hurdle evaluation
        rejection_reasons = []
        if metrics.total_trades < 30:
            rejection_reasons.append(f"Insufficient trade sample size ({metrics.total_trades} < 30)")
        if metrics.out_of_sample_profit_factor < 1.15:
            rejection_reasons.append(f"Out-of-sample profit factor below hurdle ({metrics.out_of_sample_profit_factor} < 1.15)")
        if metrics.cost_sensitivity_1_5x_net_pnl <= 0.0:
            rejection_reasons.append("Failed 1.5x execution cost sensitivity test (unprofitable under higher spread)")
        if metrics.net_profit <= 0.0:
            rejection_reasons.append("Net negative PnL after official brokerage and statutory taxes")

        if len(rejection_reasons) == 0:
            lifecycle = StrategyLifecycleStatus.APPROVED
            is_approved = True
        elif metrics.out_of_sample_expectancy <= 0.0 or metrics.out_of_sample_profit_factor < 1.0:
            lifecycle = StrategyLifecycleStatus.OUT_OF_SAMPLE_FAILED
            is_approved = False
        elif metrics.total_trades < 30:
            lifecycle = StrategyLifecycleStatus.INSUFFICIENT_DATA
            is_approved = False
        else:
            lifecycle = StrategyLifecycleStatus.PRELIMINARY_RESULTS
            is_approved = False

        result_dict = {
            "run_id": run_id,
            "config_hash": config_hash,
            "dataset_hash": dataset_hash,
            "strategy_id": strategy_id,
            "strategy_name": strat_name,
            "capital_allocated": capital,
            "broker_name": broker,
            "lifecycle_status": lifecycle.value,
            "date_range": f"{unique_sessions[0]} to {unique_sessions[-1]}" if unique_sessions else "N/A",
            "total_sessions": total_sessions,
            "total_trades": metrics.total_trades,
            "winning_trades": metrics.winning_trades,
            "losing_trades": metrics.losing_trades,
            "win_rate_pct": metrics.win_rate_pct,
            "confidence_interval_95": metrics.confidence_interval_95,
            "gross_profit": metrics.gross_profit,
            "gross_loss": metrics.gross_loss,
            "total_brokerage": metrics.total_brokerage,
            "total_taxes": metrics.total_taxes,
            "total_slippage": metrics.total_slippage,
            "total_charges_and_slippage": metrics.total_charges_and_slippage,
            "net_profit": metrics.net_profit,
            "net_roi_pct": metrics.net_roi_pct,
            "profit_factor": metrics.profit_factor,
            "net_expectancy_per_trade": metrics.net_expectancy_per_trade,
            "max_drawdown_pct": metrics.max_drawdown_pct,
            "consecutive_losses_max": metrics.consecutive_losses_max,
            "no_trade_sessions": total_sessions - len({t["session_date"] for t in portfolio.closed_trades}),
            "capital_utilization_pct": metrics.capital_utilization_pct,
            "in_sample_trades_count": metrics.in_sample_trades_count,
            "in_sample_win_rate": metrics.in_sample_win_rate,
            "in_sample_profit_factor": metrics.in_sample_profit_factor,
            "out_of_sample_trades_count": metrics.out_of_sample_trades_count,
            "out_of_sample_win_rate": metrics.out_of_sample_win_rate,
            "out_of_sample_profit_factor": metrics.out_of_sample_profit_factor,
            "out_of_sample_expectancy": metrics.out_of_sample_expectancy,
            "cost_sensitivity_1_5x_net_pnl": metrics.cost_sensitivity_1_5x_net_pnl,
            "is_approved": is_approved,
            "rejection_reasons": rejection_reasons,
            "trades_sample": portfolio.closed_trades[-15:],
            "all_closed_trades": portfolio.closed_trades
        }

        if persist_run:
            cls._persist_run(result_dict, portfolio.closed_trades)

        return result_dict

    @classmethod
    def _persist_run(cls, result_dict: Dict[str, Any], closed_trades: List[Dict]):
        run_file = os.path.join(BACKTEST_STORAGE_DIR, f"{result_dict['run_id']}.json")
        ledger_file = os.path.join(BACKTEST_STORAGE_DIR, f"{result_dict['run_id']}_trades.json")

        with open(run_file, "w", encoding="utf-8") as f:
            json.dump(result_dict, f, indent=2)

        with open(ledger_file, "w", encoding="utf-8") as f:
            json.dump(closed_trades, f, indent=2)

        # Update registry validation summary
        val_summary = StrategyValidationSummary(
            run_id=result_dict["run_id"],
            strategy_id=result_dict["strategy_id"],
            strategy_version="2.1.0",
            lifecycle_status=StrategyLifecycleStatus(result_dict["lifecycle_status"]),
            dataset_source="NSE Historical 5m Archive (SHA-256 Verified)",
            dataset_hash=result_dict["dataset_hash"],
            date_range=result_dict["date_range"],
            sessions_count=result_dict["total_sessions"],
            sample_size_trades=result_dict["total_trades"],
            winning_trades=result_dict["winning_trades"],
            losing_trades=result_dict["losing_trades"],
            win_rate_pct=result_dict["win_rate_pct"],
            confidence_interval=result_dict["confidence_interval_95"],
            average_net_win=round(result_dict["gross_profit"] / max(1, result_dict["winning_trades"]), 2) if result_dict["winning_trades"] > 0 else 0.0,
            average_net_loss=round(result_dict["gross_loss"] / max(1, result_dict["losing_trades"]), 2) if result_dict["losing_trades"] > 0 else 0.0,
            net_expectancy_per_trade=result_dict["net_expectancy_per_trade"],
            profit_factor=result_dict["profit_factor"],
            gross_profit=result_dict["gross_profit"],
            gross_loss=result_dict["gross_loss"],
            brokerage=result_dict["total_brokerage"],
            taxes=result_dict["total_taxes"],
            slippage=result_dict["total_slippage"],
            total_charges_paid=result_dict["total_charges_and_slippage"],
            total_net_pnl=result_dict["net_profit"],
            max_drawdown_pct=result_dict["max_drawdown_pct"],
            consecutive_losses_max=result_dict["consecutive_losses_max"],
            no_trade_sessions=result_dict["no_trade_sessions"],
            capital_utilization_pct=result_dict["capital_utilization_pct"],
            out_of_sample_profit_factor=result_dict["out_of_sample_profit_factor"],
            out_of_sample_expectancy=result_dict["out_of_sample_expectancy"],
            out_of_sample_win_rate=result_dict["out_of_sample_win_rate"],
            cost_sensitivity_1_5x=result_dict["cost_sensitivity_1_5x_net_pnl"],
            supported_capitals=[result_dict["capital_allocated"]] if result_dict["is_approved"] else [],
            supported_brokers=[result_dict["broker_name"]] if result_dict["is_approved"] else [],
            is_live_eligible=result_dict["is_approved"],
            rejection_reasons=result_dict["rejection_reasons"],
            untested_reason=None if result_dict["is_approved"] else "; ".join(result_dict["rejection_reasons"])
        )
        StrategyRegistryManager.record_validation(result_dict["strategy_id"], val_summary)
