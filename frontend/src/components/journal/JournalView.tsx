'use client';

import React, { useEffect, useState } from 'react';
import { api } from '@/lib/api';
import { JournalStatsResponse, JournalTradeRecord } from '@/types';
import {
  BookOpen,
  Award,
  DollarSign,
  TrendingDown,
  Layers,
  Sparkles,
  PieChart,
  Lightbulb,
  CheckCircle,
  AlertTriangle
} from 'lucide-react';

export const JournalView: React.FC = () => {
  const [stats, setStats] = useState<JournalStatsResponse | null>(null);
  const [trades, setTrades] = useState<JournalTradeRecord[]>([]);
  const [loading, setLoading] = useState<boolean>(true);
  const [selectedEnv, setSelectedEnv] = useState<string>('LIVE');

  const fetchJournalData = (env: string) => {
    setLoading(true);
    Promise.all([
      api.getJournalStats(env).catch(() => null),
      api.getJournalTrades(env).catch(() => [])
    ]).then(([s, t]) => {
      if (s) setStats(s);
      if (t) setTrades(t);
      setLoading(false);
    });
  };

  useEffect(() => {
    fetchJournalData(selectedEnv);
  }, [selectedEnv]);

  const envTabs = [
    { id: 'LIVE', label: 'Live Confirmed Trades' },
    { id: 'PAPER', label: 'Paper Trading' },
    { id: 'HISTORICAL_SAMPLE', label: 'Historical Sample' },
    { id: 'TEST_QUARANTINE', label: 'Quarantine Audit' },
  ];

  if (loading) {
    return (
      <div className="bg-[#121721] border border-[#1E2638] rounded-xl p-8 text-center text-xs font-mono text-[#94A3B8]">
        Analyzing trade journal and performance intelligence...
      </div>
    );
  }

  return (
    <div className="space-y-4">
      {/* Environment Filter Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3 bg-[#121721] border border-[#1E2638] p-3 rounded-xl">
        <div className="flex items-center gap-1.5 font-mono text-xs">
          <span className="text-[#94A3B8] mr-2 text-[11px]">ENVIRONMENT:</span>
          {envTabs.map((tab) => (
            <button
              key={tab.id}
              onClick={() => setSelectedEnv(tab.id)}
              className={`px-3 py-1 rounded-lg text-xs font-semibold transition-all ${
                selectedEnv === tab.id
                  ? tab.id === 'TEST_QUARANTINE'
                    ? 'bg-[#FF3B53]/20 text-[#FF3B53] border border-[#FF3B53]/50 shadow-sm'
                    : 'bg-[#38BDF8]/20 text-[#38BDF8] border border-[#38BDF8]/50 shadow-sm'
                  : 'bg-[#0B0E14] text-[#94A3B8] border border-[#1E2638] hover:text-white'
              }`}
            >
              {tab.label}
            </button>
          ))}
        </div>
        <div className="text-[11px] font-mono text-[#94A3B8]">
          {selectedEnv === 'TEST_QUARANTINE' ? (
            <span className="text-[#FF3B53] flex items-center gap-1 font-bold">
              <AlertTriangle className="w-3.5 h-3.5" />
              Test Quarantine (Isolated from Live Stats)
            </span>
          ) : (
            <span className="text-[#00C076] flex items-center gap-1">
              <CheckCircle className="w-3.5 h-3.5" />
              Verified Environment
            </span>
          )}
        </div>
      </div>

      {selectedEnv === 'TEST_QUARANTINE' && (
        <div className="bg-[#FF3B53]/10 border border-[#FF3B53]/30 p-3 rounded-xl flex items-center gap-2 text-xs font-mono text-[#FF3B53]">
          <AlertTriangle className="w-4 h-4 shrink-0" />
          <span>
            <strong>Quarantined Test Records:</strong> These entries (including automated verification runs and synthetic tests) are strictly quarantined from your live trading records to prevent statistical contamination.
          </span>
        </div>
      )}

      {/* Performance Intelligence Header Cards */}
      <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-3 font-mono text-xs">
        <div className="bg-[#121721] border border-[#1E2638] p-3 rounded-xl">
          <div className="text-[10px] text-[#94A3B8]">Recorded Trades</div>
          <div className="text-xl font-black text-white mt-0.5">{stats?.total_trades || trades.length}</div>
          <span className="text-[9px] text-[#00C076]">{stats?.win_count || 0} Wins / {stats?.loss_count || 0} Loss</span>
        </div>

        <div className="bg-[#121721] border border-[#00C076]/30 p-3 rounded-xl">
          <div className="text-[10px] text-[#00C076] font-bold">Win Rate</div>
          <div className="text-xl font-black text-[#00C076] mt-0.5">{stats?.win_rate_pct || 0}%</div>
          <span className="text-[9px] text-[#94A3B8]">Historical execution</span>
        </div>

        <div className="bg-[#121721] border border-[#00C076]/30 p-3 rounded-xl">
          <div className="text-[10px] text-[#00C076] font-bold">Net Realized PnL</div>
          <div className="text-xl font-black text-[#00C076] mt-0.5">
            +₹{stats?.total_net_pnl ? stats.total_net_pnl.toFixed(2) : '0.00'}
          </div>
          <span className="text-[9px] text-[#94A3B8]">After all taxes</span>
        </div>

        <div className="bg-[#121721] border border-[#1E2638] p-3 rounded-xl">
          <div className="text-[10px] text-[#94A3B8]">Brokerage &amp; Taxes</div>
          <div className="text-xl font-black text-[#FF3B53] mt-0.5">
            ₹{stats?.total_fees_and_taxes ? stats.total_fees_and_taxes.toFixed(2) : '0.00'}
          </div>
          <span className="text-[9px] text-[#94A3B8]">Groww order fees</span>
        </div>

        <div className="bg-[#121721] border border-[#FBBF24]/30 p-3 rounded-xl">
          <div className="text-[10px] text-[#FBBF24] font-bold">Fee Drag %</div>
          <div className="text-xl font-black text-[#FBBF24] mt-0.5">{stats?.fee_drag_pct || 0}%</div>
          <span className="text-[9px] text-[#94A3B8]">Fees / Gross PnL</span>
        </div>

        <div className="bg-[#121721] border border-[#38BDF8]/30 p-3 rounded-xl">
          <div className="text-[10px] text-[#38BDF8] font-bold">Profit Factor</div>
          <div className="text-xl font-black text-[#38BDF8] mt-0.5">{stats?.profit_factor || 0}</div>
          <span className="text-[9px] text-[#94A3B8]">Gross Win / Loss</span>
        </div>
      </div>

      {/* Actionable Plain-English Insights Card */}
      {stats?.plain_english_insights && stats.plain_english_insights.length > 0 && (
        <div className="bg-[#121721] border border-[#1E2638] rounded-xl p-4 shadow-xl space-y-2.5">
          <div className="flex items-center gap-2">
            <Lightbulb className="w-4 h-4 text-[#FBBF24]" />
            <h3 className="text-xs font-bold text-white uppercase tracking-wider font-mono">
              Actionable Performance Intelligence &amp; Findings:
            </h3>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-2 text-xs font-mono">
            {stats.plain_english_insights.map((insight, idx) => (
              <div key={idx} className="bg-[#0B0E14] p-3 rounded-lg border border-[#1E2638] flex items-start gap-2 text-[11px] text-[#CBD5E1] leading-relaxed">
                <span className="text-[#38BDF8] font-bold shrink-0">•</span>
                <span>{insight}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Breakdown by Regime and Strategy */}
      {stats && (stats.performance_by_regime.length > 0 || stats.performance_by_strategy.length > 0) && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 font-mono text-xs">
          {/* Regime Breakdown */}
          <div className="bg-[#121721] border border-[#1E2638] rounded-xl p-4 space-y-2">
            <h4 className="text-xs font-bold text-[#38BDF8] uppercase tracking-wider">
              Performance by Market Regime:
            </h4>
            <div className="space-y-1.5">
              {stats.performance_by_regime.map((r, i) => (
                <div key={i} className="flex items-center justify-between p-2 rounded bg-[#0B0E14] border border-[#1E2638]">
                  <span className="font-bold text-white">{r.regime}</span>
                  <div className="text-right">
                    <span className="text-[#00C076] font-bold">WR: {r.win_rate_pct}%</span>
                    <span className="text-[10px] text-[#94A3B8] block">{r.trades_count} trade(s) • +₹{r.net_pnl.toFixed(2)}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>

          {/* Strategy Breakdown */}
          <div className="bg-[#121721] border border-[#1E2638] rounded-xl p-4 space-y-2">
            <h4 className="text-xs font-bold text-[#00C076] uppercase tracking-wider">
              Performance by Strategy:
            </h4>
            <div className="space-y-1.5">
              {stats.performance_by_strategy.map((s, i) => (
                <div key={i} className="flex items-center justify-between p-2 rounded bg-[#0B0E14] border border-[#1E2638]">
                  <span className="font-bold text-white">{s.strategy_id}</span>
                  <div className="text-right">
                    <span className="text-[#00C076] font-bold">WR: {s.win_rate_pct}%</span>
                    <span className="text-[10px] text-[#94A3B8] block">{s.trades_count} trade(s) • +₹{s.net_pnl.toFixed(2)}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}

      {/* Historical Trades Ledger Table */}
      <div className="bg-[#121721] border border-[#1E2638] rounded-xl overflow-hidden shadow-xl">
        <div className="bg-[#182030] px-4 py-3 border-b border-[#1E2638] flex items-center justify-between">
          <h3 className="text-xs font-bold uppercase tracking-wider text-white font-mono flex items-center gap-2">
            <BookOpen className="w-4 h-4 text-[#00C076]" />
            <span>Recorded Trades Ledger ({trades.length})</span>
          </h3>
          <span className="text-[10px] font-mono text-[#94A3B8]">Persisted in JSON store</span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs font-mono">
            <thead className="bg-[#0B0E14] text-[#94A3B8] border-b border-[#1E2638] text-[10px]">
              <tr>
                <th className="py-2.5 px-3">Date</th>
                <th className="py-2.5 px-2">Symbol</th>
                <th className="py-2.5 px-2">Strategy</th>
                <th className="py-2.5 px-2 text-right">Qty</th>
                <th className="py-2.5 px-2 text-right">Entry (₹)</th>
                <th className="py-2.5 px-2 text-right">Exit (₹)</th>
                <th className="py-2.5 px-2 text-right">Fees (₹)</th>
                <th className="py-2.5 px-2 text-right">Net PnL (₹)</th>
                <th className="py-2.5 px-3">Exit Reason &amp; Notes</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#1E2638]">
              {trades.slice().reverse().map((t) => (
                <tr key={t.trade_id} className="hover:bg-[#182030]/60 transition-colors">
                  <td className="py-2.5 px-3 text-[#94A3B8]">{t.date}</td>
                  <td className="py-2.5 px-2 font-bold text-white">{t.symbol}</td>
                  <td className="py-2.5 px-2 text-[10px] text-[#38BDF8]">{t.strategy_id}</td>
                  <td className="py-2.5 px-2 text-right text-white">{t.quantity}</td>
                  <td className="py-2.5 px-2 text-right text-[#38BDF8]">₹{t.actual_entry.toFixed(2)}</td>
                  <td className="py-2.5 px-2 text-right text-white">₹{t.actual_exit.toFixed(2)}</td>
                  <td className="py-2.5 px-2 text-right text-[#FF3B53]">₹{t.brokerage_and_taxes.toFixed(2)}</td>
                  <td
                    className={`py-2.5 px-2 text-right font-bold ${
                      t.net_pnl > 0 ? 'text-[#00C076]' : 'text-[#FF3B53]'
                    }`}
                  >
                    {t.net_pnl > 0 ? `+₹${t.net_pnl.toFixed(2)}` : `-₹${Math.abs(t.net_pnl).toFixed(2)}`}
                  </td>
                  <td className="py-2.5 px-3 text-[#94A3B8] text-[11px] truncate max-w-xs">{t.notes}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
