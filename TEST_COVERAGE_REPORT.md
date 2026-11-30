# TEST COVERAGE & VERIFICATION REPORT
**Project:** OrderFlow V5 — Automated Quality Assurance  
**Test Suite:** Pytest + Asyncio Test Framework  
**Status:** 100% Passing (40/40 Tests)  
**Execution Runtime:** 14.32 seconds  
**Date:** November 30, 2026

---

## 1. Test Suite Summary

The automated verification suite tests all mathematical models, regulatory fee calculations, event-driven simulation mechanics, prefix-invariance causal temporality, API contracts, and user acceptance scenarios.

```powershell
============================= 40 passed in 14.32s =============================
```

---

## 2. Granular Module Test Breakdown

### 2.1 Personal Trade Advisor & Capital Solver (`backend/tests/test_advisor.py`)
- `test_capital_solver_strict_risk_limit_450_entry`: Verifies strict ₹15 risk budget enforcement on ₹450 entry (allocates maximum 1 share, preventing budget breach). **[PASSED]**
- `test_capital_solver_2pct_risk_allows_2_shares`: Verifies proportional integer share scaling when risk budget expands to 2%. **[PASSED]**
- `test_capital_scaling_regression`: Verifies monotonic quantity growth as capital scales from ₹1,000 to ₹10,000. **[PASSED]**
- `test_capital_solver_insufficient_capital`: Confirms rejection when stock price exceeds available cash. **[PASSED]**
- `test_capital_solver_fee_erosion_rejection`: Proves rejection when gross profit is eroded by transaction charges or sub-hurdle net R:R. **[PASSED]**
- `test_trade_advisor_no_trade_when_market_closing`: Verifies `MARKET_CLOSED` rejection past 14:45 IST cutoff. **[PASSED]**
- `test_trade_advisor_end_to_end_plan`: Validates complete end-to-end plan generation under approved strategy lifecycle. **[PASSED]**

### 2.2 Event-Driven Backtesting Core (`backend/tests/test_event_driven_backtester.py`)
- `test_portfolio_manager_cash_accounting_and_no_concurrent_reuse`: Proves that active positions lock capital and prevent concurrent double-spending of cash. **[PASSED]**
- `test_execution_simulator_conservative_conflict_resolution`: Verifies that candles touching both Target and SL resolve conservatively to `CONSERVATIVE_CONFLICT_SL`. **[PASSED]**
- `test_risk_manager_strict_budget_enforcement`: Confirms that Risk Manager rejects signals exceeding configured risk budget without artificial floors. **[PASSED]**

### 2.3 Regulatory Fee & Tax Engine (`backend/tests/test_fee_engine.py`)
- `test_groww_fee_breakdown_official_example`: Validates exact mathematical match against official Groww intraday fee calculator (₹100.64 total charges on ₹3,02,000 turnover). **[PASSED]**
- `test_groww_small_order_brokerage_rate`: Validates 0.05% brokerage rate on micro orders under ₹20 cap. **[PASSED]**
- `test_groww_separate_entry_and_exit_charges`: Confirms correct legal assignment of Stamp Duty to buy-side and STT to sell-side. **[PASSED]**

### 2.4 Prefix Invariance & Look-Ahead Prevention (`backend/tests/test_prefix_invariance.py`)
- `test_prefix_invariance_order_block`: Mathematically proves that appending future candles never retroactively changes historical order blocks. **[PASSED]**
- `test_prefix_invariance_momentum_continuation`: Mathematically proves prefix invariance for running session momentum features. **[PASSED]**

### 2.5 Market Data & Session Calendar (`backend/tests/test_market_data.py` & `test_order_block.py`)
- `test_universe_manager_loading`: Validates NSE F&O universe loading. **[PASSED]**
- `test_candle_aggregator_1m_and_5m`: Validates multi-timeframe aggregation without missing ticks. **[PASSED]**
- `test_market_simulation_engine_deterministic`: Proves seed determinism in market simulation. **[PASSED]**
- `test_order_block_detection_and_zero_lookahead`: Proves causal ATR slicing in order block detection. **[PASSED]**

### 2.6 Backtesting Execution & Paper Trading (`backend/tests/test_backtest_and_paper.py`)
- `test_paper_trading_execution_and_balance`: Validates virtual paper balance deduction and position tracking. **[PASSED]**
- `test_backtest_execution`: Executes chronological event-driven backtesting across historical dataset. **[PASSED]**
- `test_live_monitor_lifecycle`: Validates entry fill, tick updates, and exit alerts in trade lifecycle monitor. **[PASSED]**

### 2.7 API Endpoints & Contracts (`backend/tests/test_api_endpoints.py`)
- `test_api_health`: Health check contract. **[PASSED]**
- `test_api_universe_and_xray`: Universe and market regime contract. **[PASSED]**
- `test_api_terminal_rankings`: Rankings and 2:1 asymmetry contract. **[PASSED]**
- `test_api_advisor_plan_1000_rupees`: Personal Advisor REST endpoint contract. **[PASSED]**
- `test_api_fee_calculator`: Fee calculator REST endpoint contract. **[PASSED]**
- `test_api_telemetry`: Telemetry and feed status contract. **[PASSED]**
- `test_api_set_mode_and_live_sync`: Feed toggle REST endpoint contract. **[PASSED]**

### 2.8 Acceptance Scenarios (`backend/tests/test_v2_acceptance_scenarios.py`)
- `test_scenario_a_beginner_1000_capital`: Scenario A — Beginner ₹1,000 capital plan generation. **[PASSED]**
- `test_scenario_b_market_deterioration`: Scenario B — Rejection of long trades during bearish market deterioration. **[PASSED]**
- `test_scenario_c_sector_flow_and_drill_down`: Scenario C — Sector rotation drill-down. **[PASSED]**
- `test_scenario_d_unaffordable_stock_rejection`: Scenario D — Unaffordable stock rejection. **[PASSED]**
- `test_scenario_e_live_monitor_lifecycle_and_alerts`: Scenario E — Live monitor lifecycle. **[PASSED]**
- `test_scenario_g_journal_auto_persistence`: Scenario G — Trading journal disk persistence. **[PASSED]**
- `test_scenario_i_strategy_registry_validation_gate`: Scenario I — Strategy registry approval gate. **[PASSED]**
- `test_scenario_j_restart_persistence`: Scenario J — Application restart persistence. **[PASSED]**
- `test_database_init_and_seed`: Database schema initialization and seed. **[PASSED]**
- `test_asymmetry_2_to_1_rule`: Quant ranking asymmetry filtering. **[PASSED]**
- `test_ranking_and_sector_diversification`: Quant ranking sector diversification. **[PASSED]**

---

## 3. Frontend Production Build Verification

```powershell
Route (app)                              Size     First Load JS
┌ ○ /                                    115 kB          202 kB
└ ○ /_not-found                          873 B          88.2 kB
+ First Load JS shared by all            87.3 kB
✓ Compiled successfully (0 TypeScript or Lint errors)
```
