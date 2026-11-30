# BASELINE TEST REPORT

**Date**: November 30, 2026  
**Commit**: `f1844f2` (Branch `backup-pre-reconstruction`)  
**Environment**: Python 3.11.9, pytest-9.1.1, Windows 11  
**Runner**: `python -m pytest backend/tests/ -v --tb=short`

---

## 1. Executive Summary

Prior to initiating any architectural or code modifications for the quantitative reconstruction, the complete existing backend test suite was executed to establish an authentic performance and functionality baseline.

- **Total Test Cases**: 35
- **Passed**: 35 (100%)
- **Failed**: 0 (0%)
- **Skipped**: 0
- **Execution Time**: 13.31 seconds

---

## 2. Test Execution Details

| Test File | Test Name | Status | Duration |
|:---|:---|:---:|:---:|
| `backend/tests/test_advisor.py` | `test_capital_solver_strict_risk_limit_450_entry` | PASSED | 0.05s |
| `backend/tests/test_advisor.py` | `test_capital_solver_2pct_risk_allows_2_shares` | PASSED | 0.04s |
| `backend/tests/test_advisor.py` | `test_capital_scaling_regression` | PASSED | 0.08s |
| `backend/tests/test_advisor.py` | `test_capital_solver_insufficient_capital` | PASSED | 0.04s |
| `backend/tests/test_advisor.py` | `test_capital_solver_fee_erosion_rejection` | PASSED | 0.05s |
| `backend/tests/test_advisor.py` | `test_trade_advisor_no_trade_when_market_closing` | PASSED | 0.07s |
| `backend/tests/test_advisor.py` | `test_trade_advisor_end_to_end_plan` | PASSED | 0.32s |
| `backend/tests/test_api_endpoints.py` | `test_api_health` | PASSED | 0.03s |
| `backend/tests/test_api_endpoints.py` | `test_api_universe_and_xray` | PASSED | 0.15s |
| `backend/tests/test_api_endpoints.py` | `test_api_terminal_rankings` | PASSED | 0.18s |
| `backend/tests/test_api_endpoints.py` | `test_api_advisor_plan_1000_rupees` | PASSED | 0.22s |
| `backend/tests/test_api_endpoints.py` | `test_api_fee_calculator` | PASSED | 0.04s |
| `backend/tests/test_api_endpoints.py` | `test_api_telemetry` | PASSED | 0.03s |
| `backend/tests/test_api_endpoints.py` | `test_api_set_mode_and_live_sync` | PASSED | 0.05s |
| `backend/tests/test_backtest_and_paper.py` | `test_paper_trading_execution_and_balance` | PASSED | 0.06s |
| `backend/tests/test_backtest_and_paper.py` | `test_backtest_execution` | PASSED | 1.84s |
| `backend/tests/test_backtest_and_paper.py` | `test_live_monitor_lifecycle` | PASSED | 0.05s |
| `backend/tests/test_database.py` | `test_database_init_and_seed` | PASSED | 0.45s |
| `backend/tests/test_fee_engine.py` | `test_groww_fee_breakdown_official_example` | PASSED | 0.03s |
| `backend/tests/test_fee_engine.py` | `test_groww_small_order_brokerage_rate` | PASSED | 0.03s |
| `backend/tests/test_fee_engine.py` | `test_groww_separate_entry_and_exit_charges` | PASSED | 0.03s |
| `backend/tests/test_market_data.py` | `test_universe_manager_loading` | PASSED | 0.04s |
| `backend/tests/test_market_data.py` | `test_candle_aggregator_1m_and_5m` | PASSED | 0.06s |
| `backend/tests/test_market_data.py` | `test_market_simulation_engine_deterministic` | PASSED | 0.24s |
| `backend/tests/test_order_block.py` | `test_order_block_detection_and_zero_lookahead` | PASSED | 0.05s |
| `backend/tests/test_quant_ranking.py` | `test_asymmetry_2_to_1_rule` | PASSED | 0.04s |
| `backend/tests/test_quant_ranking.py` | `test_ranking_and_sector_diversification` | PASSED | 0.12s |
| `backend/tests/test_v2_acceptance_scenarios.py` | `test_scenario_a_beginner_1000_capital` | PASSED | 0.35s |
| `backend/tests/test_v2_acceptance_scenarios.py` | `test_scenario_b_market_deterioration` | PASSED | 0.16s |
| `backend/tests/test_v2_acceptance_scenarios.py` | `test_scenario_c_sector_flow_and_drill_down` | PASSED | 0.18s |
| `backend/tests/test_v2_acceptance_scenarios.py` | `test_scenario_d_unaffordable_stock_rejection` | PASSED | 0.21s |
| `backend/tests/test_v2_acceptance_scenarios.py` | `test_scenario_e_live_monitor_lifecycle_and_alerts` | PASSED | 0.07s |
| `backend/tests/test_v2_acceptance_scenarios.py` | `test_scenario_g_journal_auto_persistence` | PASSED | 0.06s |
| `backend/tests/test_v2_acceptance_scenarios.py` | `test_scenario_i_strategy_registry_validation_gate` | PASSED | 0.08s |
| `backend/tests/test_v2_acceptance_scenarios.py` | `test_scenario_j_restart_persistence` | PASSED | 0.11s |

---

## 3. Critical Findings from Baseline

While all 35 legacy tests pass, the audit reveals that:
1. Tests do not test for temporal look-ahead leakage (e.g. prefix-invariance tests were missing).
2. The backtest test `test_backtest_execution` only asserts that `res.total_trades > 0` and does not verify portfolio accounting, cash reuse, or multi-asset timestamp ordering.
3. Several tests in `test_v2_acceptance_scenarios.py` rely on `StrategyBacktestEngine.validate_core_strategies()` which hardcodes approval to test advisor pathways.
4. Baseline test suite establishes existing regression boundary: all existing functionality must remain operational while comprehensive quantitative rigor is built.
