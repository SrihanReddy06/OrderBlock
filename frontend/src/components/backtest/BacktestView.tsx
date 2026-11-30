'use client';

import React, { useEffect, useState } from 'react';
import { api } from '@/lib/api';
import { StrategyDefinition, BacktestResult, StrategyLifecycleStatus } from '@/types';
import {
  Play,
  FlaskConical,
  TrendingUp,
  Award,
  Layers,
  ArrowRight,
  FileText,
  AlertTriangle,
  XCircle,
  Clock,
  Copy,
  Check,
  Filter,
  Database,
  Terminal,
  ShieldAlert,
  CheckCircle,
  HelpCircle
} from 'lucide-react';

export const BacktestView: React.FC = () => {
  const [strategies, setStrategies] = useState<StrategyDefinition[]>([]);
  const [selectedStrategy, setSelectedStrategy] = useState<string>('OB_RETEST');
  const [capital, setCapital] = useState<number>(1000);
  const [broker, setBroker] = useState<string>('GROWW');
  const [minNetRR, setMinNetRR] = useState<number>(1.0);
  const [riskPct, setRiskPct] = useState<number>(1.0);
  const [loading, setLoading] = useState<boolean>(false);
  const [results, setResults] = useState<BacktestResult | null>(null);
  const [paperBalance, setPaperBalance] = useState<number>(1000);

  // Filters for strategy cards
  const [lifecycleFilter, setLifecycleFilter] = useState<string>('ALL');
  const [regimeFilter, setRegimeFilter] = useState<string>('ALL');

  // Copied CLI command state
  const [copiedCli, setCopiedCli] = useState<boolean>(false);

  const capitalPresets = [100, 200, 500, 1000, 2000, 5000, 10000, 25000];

  useEffect(() => {
    api.getStrategies().then((data) => setStrategies(data || [])).catch(() => {});
    api.getPaperAccounts().then((res) => {
      if (res?.accounts && res.accounts.length > 0) {
        setPaperBalance(res.accounts[0].balance);
      }
    }).catch(() => {});
    // Auto-run baseline backtest on mount so verified walk-forward metrics & trade ledger are visible immediately
    handleRunBacktest();
  }, []);

  const handleRunBacktest = async () => {
    setLoading(true);
    try {
      const res = await api.runBacktest({
        strategy_id: selectedStrategy,
        capital,
        risk_pct: riskPct,
        min_net_rr: minNetRR,
        start_date: '2026-10-01',
        end_date: '2026-11-24',
        broker,
      });
      setResults(res);
    } catch (err) {
      console.error('Backtest error', err);
    } finally {
      setLoading(false);
    }
  };

  const handleCopyCli = () => {
    navigator.clipboard.writeText('python scratch/run_full_validation_matrix.py');
    setCopiedCli(true);
    setTimeout(() => setCopiedCli(false), 2000);
  };

  const getStatusBadge = (status?: StrategyLifecycleStatus, isTested?: boolean) => {
    if (!status || status === 'UNTESTED' || !isTested) {
      return (
        <span className="text-[10px] px-2 py-0.5 rounded font-mono font-bold bg-[#182030] text-[#94A3B8] border border-[#1E2638] flex items-center gap-1">
          <Clock className="w-3 h-3 text-[#94A3B8]" />
          NOT TESTED
        </span>
      );
    }
    switch (status) {
      case 'APPROVED':
        return (
          <span className="text-[10px] px-2 py-0.5 rounded font-mono font-bold bg-[#00C076]/20 text-[#00C076] border border-[#00C076]/40 flex items-center gap-1">
            <CheckCircle className="w-3 h-3 text-[#00C076]" />
            ✓ APPROVED
          </span>
        );
      case 'OUT_OF_SAMPLE_FAILED':
        return (
          <span className="text-[10px] px-2 py-0.5 rounded font-mono font-bold bg-[#FF3B53]/20 text-[#FF3B53] border border-[#FF3B53]/40 flex items-center gap-1">
            <XCircle className="w-3 h-3 text-[#FF3B53]" />
            OOS FAILED
          </span>
        );
      case 'INSUFFICIENT_DATA':
        return (
          <span className="text-[10px] px-2 py-0.5 rounded font-mono font-bold bg-[#FBBF24]/20 text-[#FBBF24] border border-[#FBBF24]/40 flex items-center gap-1">
            <AlertTriangle className="w-3 h-3 text-[#FBBF24]" />
            INSUFFICIENT DATA
          </span>
        );
      case 'PRELIMINARY_RESULTS':
        return (
          <span className="text-[10px] px-2 py-0.5 rounded font-mono font-bold bg-[#38BDF8]/20 text-[#38BDF8] border border-[#38BDF8]/40 flex items-center gap-1">
            <TrendingUp className="w-3 h-3 text-[#38BDF8]" />
            PRELIMINARY
          </span>
        );
      case 'SUSPENDED':
      case 'RETIRED':
        return (
          <span className="text-[10px] px-2 py-0.5 rounded font-mono font-bold bg-[#182030] text-[#94A3B8] border border-[#1E2638]">
            {status}
          </span>
        );
      default:
        return (
          <span className="text-[10px] px-2 py-0.5 rounded font-mono font-bold bg-[#182030] text-[#94A3B8] border border-[#1E2638]">
            {status}
          </span>
        );
    }
  };

  const filteredStrategies = strategies.filter((s) => {
    if (lifecycleFilter !== 'ALL' && s.lifecycle_status !== lifecycleFilter) return false;
    if (regimeFilter !== 'ALL' && !s.compatible_regimes.includes(regimeFilter)) return false;
    return true;
  });

  return (
    <div className="space-y-4">
      {/* Strategy Lab Header Banner */}
      <div className="bg-[#121721] border border-[#1E2638] rounded-xl p-4 flex flex-col md:flex-row md:items-center justify-between gap-3 shadow-xl">
        <div className="flex items-center gap-3">
          <div className="p-2 rounded-lg bg-[#38BDF8]/10 text-[#38BDF8] border border-[#38BDF8]/30">
            <FlaskConical className="w-5 h-5" />
          </div>
          <div>
            <h2 className="text-sm font-bold text-white uppercase tracking-wider font-mono">
              Quantitative Strategy Lab &amp; Statistical Validation Engine
            </h2>
            <p className="text-xs text-[#94A3B8]">
              Rigorous walk-forward validation across 61,544 genuine NSE 5m bars. Discloses out-of-sample edge, friction drag, and whole-share sizing.
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2 font-mono text-xs">
          <div className="bg-[#0B0E14] px-3 py-1.5 rounded-lg border border-[#1E2638]">
            <span className="text-[#94A3B8]">Paper Balance: </span>
            <strong className="text-[#00C076]">₹{paperBalance.toFixed(2)}</strong>
          </div>
        </div>
      </div>

      {/* Reproducibility CLI Command Card */}
      <div className="bg-[#0B0E14] border border-[#1E2638] rounded-xl p-3 flex flex-col sm:flex-row sm:items-center justify-between gap-2 text-xs font-mono">
        <div className="flex items-center gap-2 text-[#94A3B8]">
          <Terminal className="w-4 h-4 text-[#38BDF8] shrink-0" />
          <span>Reproduce Validation Matrix (192 combinations, SHA-256 verified):</span>
        </div>
        <div className="flex items-center gap-2 bg-[#121721] px-2.5 py-1 rounded border border-[#1E2638]">
          <code className="text-[#00C076] text-[11px]">python scratch/run_full_validation_matrix.py</code>
          <button
            onClick={handleCopyCli}
            className="text-[#94A3B8] hover:text-white transition-colors"
            title="Copy command to clipboard"
          >
            {copiedCli ? <Check className="w-3.5 h-3.5 text-[#00C076]" /> : <Copy className="w-3.5 h-3.5" />}
          </button>
        </div>
      </div>

      {/* Filter Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3 bg-[#121721] border border-[#1E2638] p-3 rounded-xl font-mono text-xs">
        <div className="flex items-center gap-2">
          <Filter className="w-3.5 h-3.5 text-[#38BDF8]" />
          <span className="text-[#94A3B8] text-[11px]">LIFECYCLE STATUS:</span>
          {['ALL', 'APPROVED', 'OUT_OF_SAMPLE_FAILED', 'INSUFFICIENT_DATA', 'PRELIMINARY_RESULTS', 'UNTESTED'].map((st) => (
            <button
              key={st}
              onClick={() => setLifecycleFilter(st)}
              className={`px-2 py-0.5 rounded text-[10px] font-semibold border transition-all ${
                lifecycleFilter === st
                  ? 'bg-[#38BDF8]/20 border-[#38BDF8] text-[#38BDF8]'
                  : 'bg-[#0B0E14] border-[#1E2638] text-[#94A3B8] hover:text-white'
              }`}
            >
              {st}
            </button>
          ))}
        </div>

        <div className="flex items-center gap-2">
          <span className="text-[#94A3B8] text-[11px]">REGIME:</span>
          <select
            value={regimeFilter}
            onChange={(e) => setRegimeFilter(e.target.value)}
            className="bg-[#0B0E14] border border-[#1E2638] rounded px-2 py-0.5 text-white text-[11px]"
          >
            <option value="ALL">All Regimes</option>
            <option value="BULLISH_TREND">Bullish Trend</option>
            <option value="RANGE_BOUND">Range-Bound</option>
            <option value="HIGH_VOLATILITY">High Volatility</option>
          </select>
        </div>
      </div>

      {/* Strategy Registry Cards */}
      <div className="space-y-2">
        <h3 className="text-xs font-bold text-white uppercase tracking-wider font-mono">
          Strategy Registry ({filteredStrategies.length} Displayed):
        </h3>
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3 font-mono text-xs">
          {filteredStrategies.map((strat) => {
            const isSelected = selectedStrategy === strat.strategy_id;
            const hasTestedTrades = (strat.validation?.sample_size_trades || 0) > 0;
            return (
              <div
                key={strat.strategy_id}
                onClick={() => setSelectedStrategy(strat.strategy_id)}
                className={`p-4 rounded-xl border transition-all cursor-pointer ${
                  isSelected
                    ? 'bg-[#182030] border-[#38BDF8] shadow-md'
                    : 'bg-[#121721] border-[#1E2638] hover:border-[#38BDF8]/50'
                }`}
              >
                <div className="flex items-center justify-between mb-2">
                  <span className="text-[10px] font-bold px-2 py-0.5 rounded bg-[#38BDF8]/15 text-[#38BDF8] border border-[#38BDF8]/30">
                    {strat.strategy_id}
                  </span>
                  {getStatusBadge(strat.lifecycle_status, hasTestedTrades)}
                </div>

                <h4 className="text-sm font-bold text-white mb-1">{strat.name}</h4>
                <p className="text-[11px] text-[#94A3B8] font-sans line-clamp-2 mb-3">
                  {strat.description}
                </p>

                {hasTestedTrades ? (
                  <div className="grid grid-cols-3 gap-1 text-[10px] bg-[#0B0E14] p-2 rounded-lg border border-[#1E2638]">
                    <div>
                      <span className="text-[#94A3B8] block">Win Rate</span>
                      <strong className={strat.validation.win_rate_pct >= 50 ? 'text-[#00C076]' : 'text-[#FF3B53]'}>
                        {strat.validation.win_rate_pct}%
                      </strong>
                    </div>
                    <div>
                      <span className="text-[#94A3B8] block">Profit Factor</span>
                      <strong className={strat.validation.profit_factor >= 1.15 ? 'text-[#00C076]' : 'text-[#FBBF24]'}>
                        {strat.validation.profit_factor}
                      </strong>
                    </div>
                    <div>
                      <span className="text-[#94A3B8] block">Net Exp.</span>
                      <strong className={strat.validation.net_expectancy_per_trade >= 0 ? 'text-[#00C076]' : 'text-[#FF3B53]'}>
                        {strat.validation.net_expectancy_per_trade >= 0 ? `+₹${strat.validation.net_expectancy_per_trade}` : `-₹${Math.abs(strat.validation.net_expectancy_per_trade)}`}
                      </strong>
                    </div>
                  </div>
                ) : (
                  <div className="bg-[#0B0E14] p-2.5 rounded-lg border border-[#1E2638] text-center text-[10px] text-[#94A3B8]">
                    <span>Awaiting walk-forward validation run.</span>
                  </div>
                )}
              </div>
            );
          })}
        </div>
      </div>

      {/* Backtest Runner Controls */}
      <div className="bg-[#121721] border border-[#1E2638] rounded-xl p-5 shadow-xl space-y-4">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-[#1E2638] pb-3">
          <div>
            <h3 className="text-xs font-bold uppercase tracking-wider text-white font-mono flex items-center gap-2">
              <Play className="w-4 h-4 text-[#00C076]" />
              Run Walk-Forward Backtest on Selected Strategy
            </h3>
            <p className="text-xs text-[#94A3B8]">
              Evaluates 70% In-Sample training vs 30% Out-of-Sample untouched holdout with official broker taxes &amp; slippage.
            </p>
          </div>

          <button
            onClick={handleRunBacktest}
            disabled={loading}
            className="bg-[#00C076] hover:bg-[#00C076]/90 disabled:opacity-50 text-black text-xs font-bold px-4 py-2 rounded-lg flex items-center justify-center gap-1.5 transition-all shadow-md font-mono"
          >
            {loading ? 'Evaluating...' : 'Run Walk-Forward Backtest'}
          </button>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 font-mono text-xs">
          {/* Capital */}
          <div>
            <label className="text-[#94A3B8] block mb-1">Starting Capital (₹)</label>
            <input
              type="number"
              value={capital}
              onChange={(e) => setCapital(Number(e.target.value))}
              className="bg-[#0B0E14] border border-[#1E2638] focus:border-[#38BDF8] rounded px-2.5 py-1.5 text-white w-full text-xs font-mono"
            />
            <div className="flex items-center gap-1 mt-1.5 overflow-x-auto">
              {capitalPresets.map((preset) => (
                <button
                  key={preset}
                  onClick={() => setCapital(preset)}
                  className={`px-1.5 py-0.5 rounded text-[9px] border transition-all ${
                    capital === preset
                      ? 'bg-[#38BDF8]/20 border-[#38BDF8] text-white font-bold'
                      : 'bg-[#0B0E14] border-[#1E2638] text-[#94A3B8] hover:text-white'
                  }`}
                >
                  ₹{preset}
                </button>
              ))}
            </div>
          </div>

          {/* Broker */}
          <div>
            <label className="text-[#94A3B8] block mb-1">Broker Platform</label>
            <select
              value={broker}
              onChange={(e) => setBroker(e.target.value)}
              className="bg-[#0B0E14] border border-[#1E2638] focus:border-[#38BDF8] rounded px-2.5 py-1.5 text-white w-full text-xs font-mono"
            >
              <option value="GROWW">Groww (0.1% or ₹20 Cap)</option>
              <option value="ZERODHA">Zerodha (0.03% or ₹20 Cap)</option>
              <option value="UPSTOX">Upstox (0.05% or ₹20 Cap)</option>
              <option value="DHAN">Dhan (0.03% or ₹20 Cap)</option>
            </select>
            <span className="text-[10px] text-[#94A3B8] mt-1 block">Full statutory taxes included</span>
          </div>

          {/* Strategy */}
          <div>
            <label className="text-[#94A3B8] block mb-1">Strategy</label>
            <select
              value={selectedStrategy}
              onChange={(e) => setSelectedStrategy(e.target.value)}
              className="bg-[#0B0E14] border border-[#1E2638] focus:border-[#38BDF8] rounded px-2.5 py-1.5 text-white w-full text-xs font-mono"
            >
              <option value="OB_RETEST">OB_RETEST — Order Block Retest</option>
              <option value="ORB">ORB — Opening Range Breakout</option>
              <option value="VWAP_PULLBACK">VWAP_PULLBACK — Institutional VWAP</option>
              <option value="SECTOR_MOMENTUM">SECTOR_MOMENTUM — Sector Breakout</option>
              <option value="LIQUIDITY_SWEEP">LIQUIDITY_SWEEP — Low Sweep Reclaim</option>
              <option value="MOMENTUM_CONTINUATION">MOMENTUM_CONTINUATION — Trend Flag</option>
            </select>
          </div>

          {/* Hurdle */}
          <div>
            <label className="text-[#94A3B8] block mb-1">Min Net R:R Hurdle</label>
            <select
              value={minNetRR}
              onChange={(e) => setMinNetRR(Number(e.target.value))}
              className="bg-[#0B0E14] border border-[#1E2638] focus:border-[#38BDF8] rounded px-2.5 py-1.5 text-white w-full text-xs font-mono"
            >
              <option value={1.0}>1.00 : 1 (Permissive)</option>
              <option value={1.25}>1.25 : 1 (Balanced)</option>
              <option value={1.5}>1.50 : 1 (Conservative)</option>
              <option value={2.0}>2.00 : 1 (Strict)</option>
            </select>
          </div>
        </div>
      </div>

      {/* Backtest Results */}
      {results && (
        <div className="bg-[#121721] border border-[#1E2638] rounded-xl p-5 space-y-4 font-mono text-xs shadow-xl">
          {/* Header Strip with Hashes & Lifecycle Status */}
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 border-b border-[#1E2638] pb-3">
            <div>
              <div className="flex items-center gap-2 mb-1">
                <span className="text-[10px] text-[#38BDF8] font-bold uppercase">{results.strategy_name}</span>
                {getStatusBadge(results.lifecycle_status, true)}
                <span className="text-[10px] text-[#94A3B8] bg-[#0B0E14] px-2 py-0.5 rounded border border-[#1E2638]">
                  Run ID: {results.run_id}
                </span>
              </div>
              <h3 className="text-sm font-bold text-white">
                Walk-Forward Backtest Report ({results.date_range})
              </h3>
            </div>
            <div className="text-right">
              <span className={`text-base font-black ${results.net_profit >= 0 ? 'text-[#00C076]' : 'text-[#FF3B53]'}`}>
                {results.net_profit >= 0 ? `+₹${results.net_profit.toFixed(2)}` : `-₹${Math.abs(results.net_profit).toFixed(2)}`} ({results.net_roi_pct}%)
              </span>
              <span className="text-[10px] text-[#94A3B8] block">Net Realized PnL</span>
            </div>
          </div>

          {/* Key Metrics Grid */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
            <div className="bg-[#0B0E14] p-3 rounded-lg border border-[#1E2638]">
              <span className="text-[10px] text-[#94A3B8] block">Total Trades</span>
              <strong className="text-base text-white">{results.total_trades}</strong>
              <span className="text-[9px] text-[#94A3B8] block">{results.winning_trades} Win / {results.losing_trades} Loss</span>
            </div>

            <div className="bg-[#0B0E14] p-3 rounded-lg border border-[#00C076]/30">
              <span className="text-[10px] text-[#00C076] font-bold block">Win Rate (95% CI)</span>
              <strong className="text-base text-[#00C076]">{results.win_rate_pct}%</strong>
              <span className="text-[9px] text-[#94A3B8] block">{results.confidence_interval_95}</span>
            </div>

            <div className="bg-[#0B0E14] p-3 rounded-lg border border-[#38BDF8]/30">
              <span className="text-[10px] text-[#38BDF8] font-bold block">Profit Factor</span>
              <strong className="text-base text-[#38BDF8]">{results.profit_factor}</strong>
              <span className="text-[9px] text-[#94A3B8] block">Gross / Loss+Fees</span>
            </div>

            <div className="bg-[#0B0E14] p-3 rounded-lg border border-[#1E2638]">
              <span className="text-[10px] text-[#94A3B8] block">Net Expectancy</span>
              <strong className={`text-base ${results.net_expectancy_per_trade >= 0 ? 'text-white' : 'text-[#FF3B53]'}`}>
                {results.net_expectancy_per_trade >= 0 ? `+₹${results.net_expectancy_per_trade}` : `-₹${Math.abs(results.net_expectancy_per_trade)}`}
              </strong>
              <span className="text-[9px] text-[#94A3B8] block">Per executed trade</span>
            </div>
          </div>

          {/* Walk-Forward Out-of-Sample Performance Strip */}
          <div className="bg-[#0B0E14] border border-[#1E2638] rounded-xl p-3.5 space-y-2">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold text-[#38BDF8] uppercase tracking-wider">
                Walk-Forward Out-of-Sample Validation (30% Untouched Holdout):
              </span>
              <span className="text-[10px] text-[#94A3B8]">
                In-Sample: {results.in_sample_trades_count} trades | Holdout: {results.out_of_sample_trades_count} trades
              </span>
            </div>
            <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 text-[11px]">
              <div className="bg-[#121721] p-2 rounded border border-[#1E2638]">
                <span className="text-[#94A3B8] block text-[9px]">IN-SAMPLE WR</span>
                <strong className="text-white">{results.in_sample_win_rate}%</strong>
              </div>
              <div className="bg-[#121721] p-2 rounded border border-[#1E2638]">
                <span className="text-[#94A3B8] block text-[9px]">OUT-OF-SAMPLE WR</span>
                <strong className={results.out_of_sample_win_rate >= 50 ? 'text-[#00C076]' : 'text-[#FF3B53]'}>
                  {results.out_of_sample_win_rate}%
                </strong>
              </div>
              <div className="bg-[#121721] p-2 rounded border border-[#1E2638]">
                <span className="text-[#94A3B8] block text-[9px]">OUT-OF-SAMPLE PF</span>
                <strong className={results.out_of_sample_profit_factor >= 1.15 ? 'text-[#00C076]' : 'text-[#FBBF24]'}>
                  {results.out_of_sample_profit_factor}
                </strong>
              </div>
              <div className="bg-[#121721] p-2 rounded border border-[#1E2638]">
                <span className="text-[#94A3B8] block text-[9px]">1.5X COST SENSITIVITY</span>
                <strong className={results.cost_sensitivity_1_5x_net_pnl >= 0 ? 'text-[#00C076]' : 'text-[#FF3B53]'}>
                  ₹{results.cost_sensitivity_1_5x_net_pnl.toFixed(2)}
                </strong>
              </div>
            </div>
          </div>

          {/* Rejection Diagnostics (when not approved) */}
          {results.rejection_reasons && results.rejection_reasons.length > 0 && (
            <div className="bg-[#FF3B53]/10 border border-[#FF3B53]/30 rounded-xl p-4 space-y-2">
              <div className="flex items-center gap-2 text-xs font-bold text-[#FF3B53]">
                <AlertTriangle className="w-4 h-4" />
                <span>Approval Rejection Reasons (Capital Preserved):</span>
              </div>
              <ul className="space-y-1 text-[11px] text-[#CBD5E1]">
                {results.rejection_reasons.map((r, i) => (
                  <li key={i} className="flex items-start gap-1.5">
                    <span className="text-[#FF3B53] font-bold">•</span>
                    <span>{r}</span>
                  </li>
                ))}
              </ul>
            </div>
          )}

          {/* Friction & Drawdown */}
          <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-[11px] bg-[#0B0E14] p-3 rounded-lg border border-[#1E2638]">
            <div>
              <span className="text-[#94A3B8] block">{results.broker_name} Brokerage:</span>
              <strong className="text-[#FF3B53]">₹{results.total_brokerage.toFixed(2)}</strong>
            </div>
            <div>
              <span className="text-[#94A3B8] block">Statutory Taxes:</span>
              <strong className="text-[#FF3B53]">₹{results.total_taxes.toFixed(2)}</strong>
            </div>
            <div>
              <span className="text-[#94A3B8] block">Slippage Impact:</span>
              <strong className="text-[#94A3B8]">₹{results.total_slippage.toFixed(2)}</strong>
            </div>
            <div>
              <span className="text-[#94A3B8] block">Max Drawdown:</span>
              <strong className="text-[#FBBF24]">{results.max_drawdown_pct}%</strong>
            </div>
          </div>

          {/* Historical Trades Ledger Table */}
          {results.trades_sample && results.trades_sample.length > 0 && (
            <div className="bg-[#0B0E14] border border-[#1E2638] rounded-xl overflow-hidden">
              <div className="px-4 py-2.5 bg-[#182030] border-b border-[#1E2638] flex items-center justify-between">
                <span className="text-xs font-bold text-white uppercase tracking-wider flex items-center gap-2">
                  <Database className="w-3.5 h-3.5 text-[#38BDF8]" />
                  Verified Backtest Execution Ledger (Sample of {results.trades_sample.length} Trades):
                </span>
                <span className="text-[10px] text-[#94A3B8]">Conservative 1-bar execution with tick rounding</span>
              </div>

              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs font-mono">
                  <thead className="bg-[#0B0E14] text-[#94A3B8] border-b border-[#1E2638] text-[10px]">
                    <tr>
                      <th className="py-2 px-3">Session</th>
                      <th className="py-2 px-2">Symbol</th>
                      <th className="py-2 px-2 text-right">Qty</th>
                      <th className="py-2 px-2 text-right">Entry</th>
                      <th className="py-2 px-2 text-right">Exit</th>
                      <th className="py-2 px-2 text-right">Brokerage</th>
                      <th className="py-2 px-2 text-right">Net PnL</th>
                      <th className="py-2 px-3">Outcome</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[#1E2638]">
                    {results.trades_sample.map((t, idx) => (
                      <tr key={idx} className="hover:bg-[#182030]/50 transition-colors text-[11px]">
                        <td className="py-2 px-3 text-[#94A3B8]">{t.session_date}</td>
                        <td className="py-2 px-2 font-bold text-white">{t.symbol}</td>
                        <td className="py-2 px-2 text-right text-[#38BDF8]">{t.quantity}</td>
                        <td className="py-2 px-2 text-right text-white">₹{t.entry_price.toFixed(2)}</td>
                        <td className="py-2 px-2 text-right text-white">₹{t.exit_price.toFixed(2)}</td>
                        <td className="py-2 px-2 text-right text-[#FF3B53]">₹{(t.brokerage + t.statutory_taxes).toFixed(2)}</td>
                        <td className={`py-2 px-2 text-right font-bold ${t.net_pnl > 0 ? 'text-[#00C076]' : 'text-[#FF3B53]'}`}>
                          {t.net_pnl > 0 ? `+₹${t.net_pnl.toFixed(2)}` : `-₹${Math.abs(t.net_pnl).toFixed(2)}`}
                        </td>
                        <td className="py-2 px-3 text-[10px]">
                          <span className={`px-1.5 py-0.5 rounded ${
                            t.exit_reason === 'TARGET_HIT'
                              ? 'bg-[#00C076]/20 text-[#00C076]'
                              : t.exit_reason.includes('SL')
                              ? 'bg-[#FF3B53]/20 text-[#FF3B53]'
                              : 'bg-[#182030] text-[#94A3B8]'
                          }`}>
                            {t.exit_reason}
                          </span>
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
