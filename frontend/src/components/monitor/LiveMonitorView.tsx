'use client';

import React, { useEffect, useState } from 'react';
import { api } from '@/lib/api';
import { MonitoredTrade, TradeAlert } from '@/types';
import {
  Activity,
  Bell,
  Check,
  X,
  ShieldAlert,
  Clock,
  TrendingUp,
  TrendingDown,
  Target,
  ArrowRight,
  ExternalLink,
  AlertCircle
} from 'lucide-react';

export const LiveMonitorView: React.FC = () => {
  const [trades, setTrades] = useState<MonitoredTrade[]>([]);
  const [alerts, setAlerts] = useState<TradeAlert[]>([]);
  const [execPriceInput, setExecPriceInput] = useState<{ [tradeId: string]: string }>({});
  const [execQtyInput, setExecQtyInput] = useState<{ [tradeId: string]: string }>({});
  const [exitModalTrade, setExitModalTrade] = useState<MonitoredTrade | null>(null);
  const [exitPriceInput, setExitPriceInput] = useState<string>('');
  const [exitReasonInput, setExitReasonInput] = useState<string>('TARGET_REACHED');

  const fetchStatus = () => {
    api.getMonitorStatus().then((res) => {
      setTrades(res.active_trades || []);
      setAlerts(res.alerts || []);
    });
  };

  useEffect(() => {
    fetchStatus();
    const interval = setInterval(fetchStatus, 3000);
    return () => clearInterval(interval);
  }, []);

  const handleRecordEntry = async (trade: MonitoredTrade) => {
    const rawPrice = execPriceInput[trade.trade_id];
    const actualPrice = rawPrice ? parseFloat(rawPrice) : trade.planned_entry;
    const rawQty = execQtyInput[trade.trade_id];
    const actualQty = rawQty ? parseInt(rawQty) : trade.quantity;

    await api.recordEntry({
      trade_id: trade.trade_id,
      actual_price: actualPrice,
      actual_quantity: actualQty
    });
    fetchStatus();
  };

  const handleConfirmExit = async () => {
    if (!exitModalTrade) return;
    const price = parseFloat(exitPriceInput) || exitModalTrade.target_price;
    await api.recordExit({
      trade_id: exitModalTrade.trade_id,
      actual_price: price,
      reason: exitReasonInput
    });
    setExitModalTrade(null);
    fetchStatus();
  };

  return (
    <div className="space-y-4">
      {/* Active Position Guidance Banner */}
      <div className="bg-[#121721] border border-[#1E2638] rounded-xl p-4 flex flex-col md:flex-row md:items-center justify-between gap-3 shadow-xl">
        <div className="flex items-center gap-3">
          <div className="p-2 rounded-lg bg-[#38BDF8]/10 text-[#38BDF8] border border-[#38BDF8]/30">
            <Activity className="w-5 h-5 animate-pulse" />
          </div>
          <div>
            <h2 className="text-sm font-bold text-white uppercase tracking-wider font-mono">
              Live Trade Guidance &amp; Position Monitor
            </h2>
            <p className="text-xs text-[#94A3B8]">
              Tracks live prices, distances to target and stop, and alerts you when broker exit actions are required.
            </p>
          </div>
        </div>

        <div className="flex items-center gap-2 font-mono text-xs">
          <div className="bg-[#0B0E14] px-3 py-1.5 rounded-lg border border-[#1E2638] flex items-center gap-1.5 text-[#FBBF24]">
            <Clock className="w-3.5 h-3.5" />
            <span>Square-Off Cutoff: <strong>15:15 IST</strong></span>
          </div>
        </div>
      </div>

      {/* Monitored Trades Card */}
      <div className="bg-[#121721] border border-[#1E2638] rounded-xl overflow-hidden shadow-xl">
        <div className="bg-[#182030] px-4 py-3 border-b border-[#1E2638] flex items-center justify-between">
          <h3 className="text-xs font-bold uppercase tracking-wider text-white font-mono flex items-center gap-2">
            <span>Active Monitored Trades ({trades.length})</span>
          </h3>
          <span className="text-[10px] font-mono text-[#00C076]">Persistent Across Navigation</span>
        </div>

        {trades.length === 0 ? (
          <div className="p-10 text-center text-xs font-mono text-[#94A3B8] space-y-2">
            <AlertCircle className="w-6 h-6 text-[#94A3B8] mx-auto opacity-50" />
            <p>No active trades currently under monitoring.</p>
            <p className="text-[11px] text-[#64748B]">
              Go to the <strong>Today</strong> tab, configure your capital, and click &quot;Start Guided Trade&quot; to begin monitoring.
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-xs font-mono">
              <thead className="bg-[#0B0E14] text-[#94A3B8] border-b border-[#1E2638] text-[10px]">
                <tr>
                  <th className="py-2.5 px-3">Stock &amp; Sector</th>
                  <th className="py-2.5 px-2">Status</th>
                  <th className="py-2.5 px-2 text-right">Planned Entry</th>
                  <th className="py-2.5 px-2 text-right">Actual Entry</th>
                  <th className="py-2.5 px-2 text-right">Target</th>
                  <th className="py-2.5 px-2 text-right">Stop Loss</th>
                  <th className="py-2.5 px-2 text-right">Live P&amp;L (Net)</th>
                  <th className="py-2.5 px-3 text-center">Action Required</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[#1E2638]">
                {trades.map((t) => {
                  const isProfit = t.net_pnl >= 0;
                  return (
                    <tr key={t.trade_id} className="hover:bg-[#182030]/60 transition-colors">
                      <td className="py-3 px-3">
                        <span className="font-bold text-white block text-sm">{t.symbol}</span>
                        <span className="text-[10px] text-[#94A3B8]">{t.sector || 'NSE Cash'} • {t.quantity} share(s)</span>
                      </td>

                      <td className="py-3 px-2">
                        <span
                          className={`text-[9px] px-2 py-0.5 rounded font-bold uppercase tracking-wider ${
                            t.status === 'ACTIVE_TRADE'
                              ? 'bg-[#00C076]/20 text-[#00C076] border border-[#00C076]/40'
                              : t.status === 'ENTRY_CONFIRMED'
                              ? 'bg-[#38BDF8]/20 text-[#38BDF8] border border-[#38BDF8]/40 animate-pulse'
                              : t.status === 'TARGET_REACHED'
                              ? 'bg-[#00C076] text-black font-bold'
                              : t.status === 'STOP_LOSS_REACHED'
                              ? 'bg-[#FF3B53] text-white font-bold'
                              : 'bg-[#182030] text-[#94A3B8] border border-[#1E2638]'
                          }`}
                        >
                          {t.status.replace(/_/g, ' ')}
                        </span>
                      </td>

                      <td className="py-3 px-2 text-right text-[#38BDF8]">₹{t.planned_entry.toFixed(2)}</td>

                      <td className="py-3 px-2 text-right font-bold text-white">
                        {t.actual_entry ? `₹${t.actual_entry.toFixed(2)}` : 'Pending Fill'}
                      </td>

                      <td className="py-3 px-2 text-right text-[#00C076]">
                        <span>₹{t.target_price.toFixed(2)}</span>
                        {t.distance_to_target_pct !== undefined && t.status === 'ACTIVE_TRADE' && (
                          <span className="text-[9px] text-[#94A3B8] block">{t.distance_to_target_pct}% away</span>
                        )}
                      </td>

                      <td className="py-3 px-2 text-right text-[#FF3B53]">
                        <span>₹{t.stop_loss_price.toFixed(2)}</span>
                        {t.distance_to_stop_pct !== undefined && t.status === 'ACTIVE_TRADE' && (
                          <span className="text-[9px] text-[#94A3B8] block">{t.distance_to_stop_pct}% away</span>
                        )}
                      </td>

                      <td className="py-3 px-2 text-right font-mono">
                        {t.status === 'ACTIVE_TRADE' ? (
                          <div>
                            <span className={`text-sm font-black ${isProfit ? 'text-[#00C076]' : 'text-[#FF3B53]'}`}>
                              {isProfit ? '+' : ''}₹{t.net_pnl.toFixed(2)}
                            </span>
                            <span className="text-[9px] text-[#94A3B8] block">Gross: ₹{t.gross_pnl.toFixed(2)}</span>
                          </div>
                        ) : t.status === 'TARGET_REACHED' ? (
                          <span className="text-sm font-black text-[#00C076]">+₹{t.net_pnl.toFixed(2)}</span>
                        ) : t.status === 'STOP_LOSS_REACHED' ? (
                          <span className="text-sm font-black text-[#FF3B53]">-₹{Math.abs(t.net_pnl).toFixed(2)}</span>
                        ) : (
                          <span className="text-[#94A3B8] text-[11px]">Awaiting Entry</span>
                        )}
                      </td>

                      <td className="py-3 px-3 text-center">
                        {t.status === 'WAITING_FOR_ENTRY' || t.status === 'ENTRY_CONFIRMED' ? (
                          <div className="flex items-center justify-center gap-1.5">
                            <input
                              type="number"
                              placeholder={`₹${t.planned_entry}`}
                              value={execPriceInput[t.trade_id] || ''}
                              onChange={(e) =>
                                setExecPriceInput({ ...execPriceInput, [t.trade_id]: e.target.value })
                              }
                              className="w-16 bg-[#0B0E14] border border-[#1E2638] rounded px-1.5 py-0.5 text-[10px] text-white"
                            />
                            <button
                              onClick={() => handleRecordEntry(t)}
                              className="bg-[#00C076] hover:bg-[#00C076]/90 text-black px-2.5 py-1 rounded text-[10px] font-bold"
                            >
                              Confirm Fill
                            </button>
                          </div>
                        ) : t.status === 'ACTIVE_TRADE' ? (
                          <button
                            onClick={() => {
                              setExitModalTrade(t);
                              setExitPriceInput(t.target_price.toString());
                            }}
                            className="bg-[#FF3B53] hover:bg-[#FF3B53]/90 text-white px-3 py-1 rounded text-[10px] font-bold"
                          >
                            Record Exit
                          </button>
                        ) : (
                          <span className="text-[10px] text-[#00C076] font-bold">Auto-Logged to Journal ✓</span>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Real-time Alerts Log */}
      <div className="bg-[#121721] border border-[#1E2638] rounded-xl p-4 shadow-xl">
        <h3 className="text-xs font-bold uppercase tracking-wider text-white mb-3 flex items-center gap-2 font-mono">
          <Bell className="w-4 h-4 text-[#FBBF24]" />
          Real-Time Execution Alerts &amp; Notifications
        </h3>
        <div className="bg-[#0B0E14] border border-[#1E2638] rounded-lg p-3 text-xs font-mono space-y-2 max-h-56 overflow-y-auto">
          {alerts.length === 0 ? (
            <div className="text-[#94A3B8]">No execution alerts logged yet.</div>
          ) : (
            alerts.slice().reverse().map((a, i) => (
              <div key={i} className="flex items-start gap-2 border-b border-[#182030] pb-1.5">
                <span className="text-[#94A3B8] text-[10px]">
                  {new Date(a.timestamp).toLocaleTimeString('en-IN', { hour12: false })}
                </span>
                <span className="font-bold text-[#38BDF8]">[{a.symbol}]</span>
                <span className="text-[#E2E8F0]">{a.message}</span>
              </div>
            ))
          )}
        </div>
      </div>

      {/* Exit Confirmation Modal */}
      {exitModalTrade && (
        <div className="fixed inset-0 z-50 bg-black/80 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-[#121721] border border-[#1E2638] rounded-2xl max-w-md w-full p-6 shadow-2xl relative space-y-4">
            <button
              onClick={() => setExitModalTrade(null)}
              className="absolute top-4 right-4 text-[#94A3B8] hover:text-white p-1 rounded hover:bg-[#182030]"
            >
              <X className="w-5 h-5" />
            </button>

            <div>
              <span className="text-[10px] font-mono text-[#FF3B53] uppercase tracking-wider block font-bold">
                Exit Position Confirmation
              </span>
              <h3 className="text-base font-bold text-white mt-1">
                Record Exit for {exitModalTrade.symbol} ({exitModalTrade.quantity} share)
              </h3>
            </div>

            <div className="space-y-3 font-mono text-xs">
              <div>
                <label className="text-[#94A3B8] block mb-1">Actual Sold Price (₹):</label>
                <input
                  type="number"
                  step="0.05"
                  value={exitPriceInput}
                  onChange={(e) => setExitPriceInput(e.target.value)}
                  className="bg-[#0B0E14] border border-[#1E2638] focus:border-[#38BDF8] rounded px-2.5 py-1.5 text-white w-full text-xs font-mono"
                />
              </div>

              <div>
                <label className="text-[#94A3B8] block mb-1">Exit Reason:</label>
                <select
                  value={exitReasonInput}
                  onChange={(e) => setExitReasonInput(e.target.value)}
                  className="bg-[#0B0E14] border border-[#1E2638] focus:border-[#38BDF8] rounded px-2.5 py-1.5 text-white w-full text-xs font-mono"
                >
                  <option value="TARGET_REACHED">Target Reached (Full Profit)</option>
                  <option value="STOP_LOSS_REACHED">Stop Loss Hit (Disciplined Exit)</option>
                  <option value="EARLY_EXIT">Early Profit Taking / Reversal</option>
                  <option value="TIME_SQUARE_OFF">15:15 IST Session Square-Off</option>
                  <option value="MANUAL_EXIT">Manual Exit</option>
                </select>
              </div>

              <div className="p-3 rounded-lg bg-[#00C076]/10 border border-[#00C076]/30 text-[11px] text-[#CBD5E1]">
                Confirming exit will calculate exact realized P&amp;L minus Groww brokerage and statutory taxes, and automatically update your <strong>Trading Journal</strong>.
              </div>

              <div className="flex gap-2 pt-2">
                <button
                  onClick={() => setExitModalTrade(null)}
                  className="flex-1 py-2 rounded-lg bg-[#182030] text-[#94A3B8] hover:text-white font-bold"
                >
                  Cancel
                </button>
                <button
                  onClick={handleConfirmExit}
                  className="flex-1 py-2 rounded-lg bg-[#00C076] hover:bg-[#00C076]/90 text-black font-bold flex items-center justify-center gap-1"
                >
                  <span>Confirm &amp; Log to Journal</span>
                  <Check className="w-4 h-4" />
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
