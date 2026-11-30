export interface RankedStock {
  symbol: string;
  company_name: string;
  sector: string;
  ltp: number;
  change_pct: number;
  session_open: number;
  session_high: number;
  session_low: number;
  excursion_up: number;
  excursion_down: number;
  dominant_direction: 'BULLISH' | 'BEARISH' | 'CHOPPY';
  asymmetry_ratio: number;
  asymmetry_label?: string;
  previous_close?: number;
  excursion_from_open_pct?: number;
  strength_score: number;
  rank_in_direction?: number;
  percentile_rank: number;
  is_top_contender: boolean;
  is_selected_pick: boolean;
  has_event_today: boolean;
  sparkline?: number[];
  oi_build_up?: string;
  oi_change_pct?: number | null;
}

export interface TrajectoryPoint {
  time: string;
  timestamp: number;
  price: number;
  normalized_val: number;
}

export interface StockTrajectory {
  symbol: string;
  sector: string;
  company_name: string;
  ltp: number;
  session_open: number;
  adr: number;
  points: TrajectoryPoint[];
}

export interface MarketRankingSnapshot {
  snapshot_time: string;
  bullish_top_20: RankedStock[];
  bearish_top_20: RankedStock[];
  bullish_picks: RankedStock[];
  bearish_picks: RankedStock[];
  all_ranked: RankedStock[];
  total_universe_count: number;
  bullish_count: number;
  bearish_count: number;
  choppy_count: number;
}

export interface SectorFlowItem {
  sector: string;
  stock_count: number;
  advancing_count: number;
  declining_count: number;
  average_change_pct: number;
  average_strength: number;
  relative_strength: number;
  dominant_flow: 'LEADING' | 'LAGGING' | 'NEUTRAL';
}

export interface MarketRegimeAssessment {
  market_regime: string;
  regime_label: string;
  breadth_pct: number;
  advance_decline_ratio: number;
  advancing_count: number;
  declining_count: number;
  choppy_count: number;
  average_market_change_pct: number;
  volatility_score: number;
  strategy_compatibility: string[];
  supporting_evidence: string[];
  risk_conditions: string;
  is_long_favorable: boolean;
  data_freshness: string;
}

export interface MarketXRayData {
  total_universe: number;
  advancing_count: number;
  declining_count: number;
  unchanged_count?: number;
  bullish_count?: number;
  bearish_count?: number;
  choppy_count: number;
  missing_stale_count?: number;
  regime: MarketRegimeAssessment;
  bucket_gt_3: number;
  bucket_1_to_3: number;
  bucket_0_to_1: number;
  bucket_0_to_minus_1: number;
  bucket_minus_1_to_minus_3: number;
  bucket_lt_minus_3: number;
  sector_flows: SectorFlowItem[];
}

export interface SectorDrillDownStock {
  symbol: string;
  company_name: string;
  ltp: number;
  change_pct: number;
  strength_score: number;
  dominant_direction: string;
  has_active_order_block: boolean;
  is_affordable: boolean;
  rejection_reason?: string | null;
}

export interface SectorDrillDownResult {
  sector: string;
  dominant_flow: string;
  average_change_pct: number;
  stock_count: number;
  advancing_count: number;
  declining_count: number;
  leading_stocks: SectorDrillDownStock[];
  affordable_candidates: SectorDrillDownStock[];
  rejected_candidates: SectorDrillDownStock[];
  active_order_blocks_count: number;
}

export interface OrderBlockZone {
  id: string;
  symbol: string;
  ob_type: 'BULLISH' | 'BEARISH';
  formation_time: string;
  confirmation_time: string;
  high_boundary: number;
  low_boundary: number;
  zone_entry_z: number;
  invalidation_level: number;
  has_fvg: boolean;
  displacement_atr_mult: number;
  status: 'UNTESTED' | 'RETESTED' | 'INVALIDATED';
}

export interface LiquidityLevelSet {
  order_block_id: string;
  symbol: string;
  direction: 'BULLISH' | 'BEARISH';
  z_level: number;
  s1: number;
  s2: number;
  s3: number;
  s4: number;
  r1: number;
  r2: number;
  r3: number;
  r4: number;
  gross_risk_reward: number;
}

export interface GrowwFeeBreakdown {
  brokerage_buy: number;
  brokerage_sell: number;
  brokerage_total: number;
  stt: number;
  exchange_charges: number;
  sebi_charges: number;
  ipft_charges: number;
  gst: number;
  stamp_duty: number;
  total_charges: number;
  break_even_price: number;
  net_pnl: number;
}

export interface ConditionalTradePlan {
  plan_id: string;
  generated_at: string;
  symbol: string;
  company_name: string;
  sector: string;
  direction: string;
  is_no_trade: boolean;
  decision?: string;
  decision_label?: string;
  plain_english_summary?: string;
  rejection_reasons: string[];
  user_capital: number;
  recommended_entry_price?: number;
  target_selling_price?: number;
  stop_loss_price?: number;
  break_even_price?: number;
  allocated_quantity?: number;
  investment_required?: number;
  gross_potential_profit?: number;
  total_charges_target?: number;
  total_charges_sl?: number;
  estimated_slippage?: number;
  net_potential_profit?: number;
  estimated_sl_cost?: number;
  max_loss_rupees?: number;
  net_risk_reward?: number;
  statistical_expectancy?: number;
  statistical_evidence?: string;
  execution_uncertainty?: string;
  validation_tier?: string;
  real_money_locked?: boolean;
  recommended_entry_range?: [number, number];
  fee_drag_pct?: number;
  broker_name?: string;
  rejection_diagnostics?: {
    total_stocks_scanned: number;
    stocks_affordable: number;
    stocks_with_valid_setups: number;
    rejected_by_market_conditions: number;
    rejected_by_trading_charges: number;
    rejected_by_risk_constraints: number;
    rejected_by_strategy_evidence: number;
    closest_rejected_setups: Array<{
      symbol: string;
      company_name: string;
      price: number;
      reason: string;
    }>;
  };
  strategy_id?: string;
  strategy_name?: string;
  entry_confirmation_conditions: string[];
  trade_validity_and_expiration: string;
  reasons_for_selection: string[];
  step_by_step_broker_guide?: string[];
  alternative_setups: Array<{
    symbol: string;
    company_name: string;
    entry_price: number;
    target_price: number;
    stop_loss: number;
    quantity: number;
    net_profit: number;
    net_risk_reward: number;
  }>;
}

export interface MonitoredTrade {
  trade_id: string;
  plan_id: string;
  symbol: string;
  direction: string;
  status: string;
  strategy_id?: string;
  market_regime?: string;
  sector?: string;
  environment?: string;
  planned_entry: number;
  actual_entry?: number;
  target_price: number;
  stop_loss_price: number;
  quantity: number;
  capital_allocated: number;
  current_price?: number;
  distance_to_target_pct?: number;
  distance_to_stop_pct?: number;
  trade_duration_minutes?: number;
  square_off_deadline?: string;
  entry_time?: string;
  exit_time?: string;
  exit_price?: number;
  gross_pnl: number;
  brokerage_and_taxes?: number;
  net_pnl: number;
  exit_reason?: string;
}

export interface TradeAlert {
  timestamp: string;
  symbol: string;
  event_type: string;
  message: string;
}

export interface DataTelemetrySnapshot {
  status_label: string;
  api_status?: string;
  market_session_status?: string;
  is_live: boolean;
  is_market_open?: boolean;
  is_intraday_entry_allowed?: boolean;
  is_stale: boolean;
  is_recommendation_enabled: boolean;
  expected_instruments: number;
  subscribed_instruments: number;
  fresh_quotes_count: number;
  missing_instruments_count: number;
  market_coverage_pct: number;
  last_tick_timestamp: string | null;
  last_verified_exchange_time?: string | null;
  staleness_seconds: number;
  active_mode: string;
  data_source?: string;
  session_info?: {
    current_time_ist: string;
    current_date_ist: string;
    is_trading_day: boolean;
    holiday_name?: string | null;
    session_status: string;
    status_label: string;
    is_market_open: boolean;
    is_intraday_entry_allowed: boolean;
    square_off_time: string;
    minutes_to_square_off: number;
    next_session_open_time?: string | null;
  };
}

export type StrategyLifecycleStatus =
  | 'UNTESTED'
  | 'RESEARCH_IN_PROGRESS'
  | 'INSUFFICIENT_DATA'
  | 'PRELIMINARY_RESULTS'
  | 'OUT_OF_SAMPLE_FAILED'
  | 'PAPER_TESTING'
  | 'APPROVED'
  | 'SUSPENDED'
  | 'RETIRED';

export interface StrategyValidationSummary {
  run_id?: string;
  strategy_id: string;
  strategy_version?: string;
  lifecycle_status: StrategyLifecycleStatus;
  dataset_source?: string;
  dataset_hash?: string;
  date_range?: string;
  sessions_count?: number;
  sample_size_trades: number;
  winning_trades?: number;
  losing_trades?: number;
  win_rate_pct: number;
  confidence_interval?: string;
  profit_factor: number;
  max_drawdown_pct: number;
  net_expectancy_per_trade: number;
  total_net_pnl: number;
  total_charges_paid: number;
  consecutive_losses_max: number;
  capital_utilization_pct?: number;
  out_of_sample_profit_factor?: number | null;
  out_of_sample_expectancy?: number | null;
  cost_sensitivity_1_5x?: number | null;
  supported_capitals?: number[];
  supported_brokers?: string[];
  is_live_eligible: boolean;
  rejection_reasons?: string[];
  untested_reason?: string | null;
}

export interface StrategyDefinition {
  strategy_id: string;
  name: string;
  version: string;
  tagline: string;
  description: string;
  lifecycle_status: StrategyLifecycleStatus;
  compatible_regimes: string[];
  required_data: string[];
  entry_conditions: string[];
  confirmation_rules: string[];
  invalidation_rules: string[];
  target_selection_rule: string;
  stop_loss_rule: string;
  max_holding_bars: number;
  is_validated: boolean;
  validation: StrategyValidationSummary;
}

export interface RegimePerformance {
  regime: string;
  trades_count: number;
  win_rate_pct: number;
  net_pnl: number;
  profit_factor: number;
}

export interface HistoricalBacktestTrade {
  trade_id: string;
  session_date: string;
  date?: string;
  symbol: string;
  strategy_id: string;
  direction: string;
  quantity: number;
  entry_time: string;
  entry_price: number;
  target_price: number;
  stop_loss_price: number;
  exit_time: string;
  exit_price: number;
  exit_reason: string;
  gross_pnl: number;
  brokerage: number;
  statutory_taxes: number;
  brokerage_and_taxes?: number;
  slippage_cost: number;
  net_pnl: number;
  market_regime: string;
  is_out_of_sample?: boolean;
}

export interface BacktestResult {
  run_id: string;
  config_hash: string;
  dataset_hash: string;
  strategy_id: string;
  strategy_name: string;
  capital_allocated: number;
  broker_name: string;
  lifecycle_status: StrategyLifecycleStatus;
  date_range: string;
  total_sessions: number;
  total_trades: number;
  winning_trades: number;
  losing_trades: number;
  win_rate_pct: number;
  confidence_interval_95: string;
  gross_profit: number;
  gross_loss: number;
  total_brokerage: number;
  total_taxes: number;
  total_slippage: number;
  total_charges_and_slippage: number;
  total_brokerage_and_taxes?: number;
  total_slippage_cost?: number;
  net_profit: number;
  net_roi_pct: number;
  profit_factor: number;
  net_expectancy_per_trade: number;
  max_drawdown_pct: number;
  consecutive_losses_max: number;
  consecutive_losses?: number;
  no_trade_sessions: number;
  capital_utilization_pct: number;
  in_sample_trades_count: number;
  in_sample_win_rate: number;
  in_sample_profit_factor: number;
  out_of_sample_trades_count: number;
  out_of_sample_win_rate: number;
  out_of_sample_profit_factor: number;
  out_of_sample_expectancy: number;
  cost_sensitivity_1_5x_net_pnl: number;
  is_approved: boolean;
  rejection_reasons: string[];
  regime_breakdown: RegimePerformance[];
  trades_sample: HistoricalBacktestTrade[];
}

export interface JournalTradeRecord {
  trade_id: string;
  date: string;
  symbol: string;
  strategy_id: string;
  market_regime: string;
  sector: string;
  direction: string;
  quantity: number;
  planned_entry: number;
  actual_entry: number;
  actual_exit: number;
  gross_pnl: number;
  brokerage_and_taxes: number;
  net_pnl: number;
  exit_reason: string;
  notes: string;
}

export interface RegimePerformanceStat {
  regime: string;
  trades_count: number;
  win_rate_pct: number;
  net_pnl: number;
}

export interface StrategyPerformanceStat {
  strategy_id: string;
  trades_count: number;
  win_rate_pct: number;
  net_pnl: number;
}

export interface JournalStatsResponse {
  total_trades: number;
  win_count: number;
  loss_count: number;
  win_rate_pct: number;
  total_gross_pnl: number;
  total_fees_and_taxes: number;
  total_net_pnl: number;
  fee_drag_pct: number;
  profit_factor: number;
  average_win_net: number;
  average_loss_net: number;
  performance_by_regime: RegimePerformanceStat[];
  performance_by_strategy: StrategyPerformanceStat[];
  plain_english_insights: string[];
}
