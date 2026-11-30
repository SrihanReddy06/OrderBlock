import axios from 'axios';
import {
  MarketRankingSnapshot,
  MarketXRayData,
  SectorDrillDownResult,
  ConditionalTradePlan,
  GrowwFeeBreakdown,
  MonitoredTrade,
  TradeAlert,
  DataTelemetrySnapshot,
  StrategyDefinition,
  BacktestResult,
  JournalTradeRecord,
  JournalStatsResponse,
} from '@/types';

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

const client = axios.create({
  baseURL: `${API_BASE}/api/v1`,
  timeout: 10000,
});

export const api = {
  // Market & Universe
  getUniverse: () => client.get('/market/universe').then((r) => r.data),
  getMarketXRay: (): Promise<MarketXRayData> => client.get('/market/xray').then((r) => r.data),
  getSectorDrillDown: (sector: string, capital = 1000): Promise<SectorDrillDownResult> =>
    client.get(`/market/sector/${sector}/drill-down?capital=${capital}`).then((r) => r.data),
  getQuotes: () => client.get('/market/quotes').then((r) => r.data),
  getTelemetry: (): Promise<DataTelemetrySnapshot> => client.get('/market/telemetry').then((r) => r.data),
  setMarketMode: (mode: string) => client.post('/market/set-mode', { mode }).then((r) => r.data),
  syncLiveQuotes: () => client.post('/market/sync-live').then((r) => r.data),
  setUpstoxCredentials: (data: { access_token?: string; api_key?: string; api_secret?: string }) =>
    client.post('/market/set-credentials', data).then((r) => r.data),

  // Terminal & Charts
  getRankings: (): Promise<MarketRankingSnapshot> => client.get('/terminal/rankings').then((r) => r.data),
  getTrajectories: () => client.get('/terminal/trajectories').then((r) => r.data),
  getCandles: (symbol: string, timeframe = '5m') =>
    client.get(`/terminal/candles/${symbol}?timeframe=${timeframe}`).then((r) => r.data),
  getOrderBlocks: (symbol: string) => client.get(`/terminal/orderblocks/${symbol}`).then((r) => r.data),

  // Personal Trade Advisor
  generatePlan: (data: {
    capital: number;
    risk_pct?: number;
    risk_rupees?: number;
    min_net_rr?: number;
    broker?: string;
    strategy?: string;
  }): Promise<ConditionalTradePlan> => client.post('/advisor/plan', data).then((r) => r.data),

  calculateFees: (data: {
    quantity: number;
    buy_price: number;
    sell_price: number;
  }): Promise<GrowwFeeBreakdown> => client.post('/advisor/calculate-fees', data).then((r) => r.data),

  // Live Trade Monitor
  getMonitorStatus: (): Promise<{ active_trades: MonitoredTrade[]; alerts: TradeAlert[] }> =>
    client.get('/monitor/status').then((r) => r.data),
  startTrade: (data: {
    plan_id: string;
    symbol: string;
    entry_price: number;
    target_price: number;
    stop_loss_price: number;
    quantity: number;
    capital: number;
    strategy_id?: string;
    market_regime?: string;
    sector?: string;
  }) => client.post('/monitor/start-trade', data).then((r) => r.data),
  recordEntry: (data: { trade_id: string; actual_price: number; actual_quantity?: number }) =>
    client.post('/monitor/record-entry', data).then((r) => r.data),
  recordExit: (data: { trade_id: string; actual_price: number; reason?: string }) =>
    client.post('/monitor/record-exit', data).then((r) => r.data),

  // Journal
  getJournalTrades: (environment?: string): Promise<JournalTradeRecord[]> =>
    client.get('/journal/trades', { params: environment ? { environment } : {} }).then((r) => r.data),
  getJournalStats: (environment?: string): Promise<JournalStatsResponse> =>
    client.get('/journal/stats', { params: environment ? { environment } : {} }).then((r) => r.data),

  // Strategy Lab & Backtest
  getStrategies: (): Promise<StrategyDefinition[]> => client.get('/backtest/strategies').then((r) => r.data),
  getCompatibleStrategies: (regime: string): Promise<StrategyDefinition[]> =>
    client.get(`/backtest/strategies/compatible/${regime}`).then((r) => r.data),
  runBacktest: (data: {
    strategy_id?: string;
    capital: number;
    risk_pct?: number;
    min_net_rr?: number;
    start_date?: string;
    end_date?: string;
    broker?: string;
  }): Promise<BacktestResult> => client.post('/backtest/run', data).then((r) => r.data),

  // Paper Trading
  getPaperAccounts: () => client.get('/paper/accounts').then((r) => r.data),
  executePaperOrder: (data: any) => client.post('/paper/execute', data).then((r) => r.data),
  getPaperHistory: () => client.get('/paper/history').then((r) => r.data),
};
