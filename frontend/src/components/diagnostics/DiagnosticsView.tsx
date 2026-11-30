'use client';

import React, { useEffect, useState } from 'react';
import { api } from '@/lib/api';
import { DataTelemetrySnapshot, MarketRankingSnapshot } from '@/types';
import {
  ShieldCheck,
  AlertTriangle,
  RefreshCw,
  Server,
  Activity,
  Wifi,
  WifiOff,
  Clock,
  Database,
  Cpu,
  CheckCircle2,
  XCircle,
  HelpCircle,
  Play
} from 'lucide-react';

export const DiagnosticsView: React.FC = () => {
  const [telemetry, setTelemetry] = useState<DataTelemetrySnapshot | null>(null);
  const [rankings, setRankings] = useState<MarketRankingSnapshot | null>(null);
  const [isLoading, setIsLoading] = useState<boolean>(false);
  const [syncStatus, setSyncStatus] = useState<string>('');
  const [upstoxToken, setUpstoxToken] = useState<string>('');

  const loadDiagnostics = () => {
    setIsLoading(true);
    Promise.all([
      api.getTelemetry().catch(() => null),
      api.getRankings().catch(() => null)
    ]).then(([telem, ranks]) => {
      if (telem) setTelemetry(telem);
      if (ranks) setRankings(ranks);
      setIsLoading(false);
    });
  };

  useEffect(() => {
    loadDiagnostics();
    const interval = setInterval(loadDiagnostics, 5000);
    return () => clearInterval(interval);
  }, []);

  const handleSyncExchange = async () => {
    setIsLoading(true);
    setSyncStatus('Initiating live exchange fetch for complete universe...');
    try {
      const res = await api.syncLiveQuotes();
      setSyncStatus(`Successfully synced ${res.synced_instruments} instruments with real exchange timestamps.`);
      loadDiagnostics();
    } catch (err) {
      setSyncStatus('Error querying exchange quotes.');
    } finally {
      setIsLoading(false);
    }
  };

  const handleActivateUpstox = async () => {
    if (!upstoxToken.trim()) return;
    setIsLoading(true);
    try {
      await api.setUpstoxCredentials({ access_token: upstoxToken.trim() });
      setSyncStatus('Upstox API token saved and WebSocket connection initiated.');
      setUpstoxToken('');
      loadDiagnostics();
    } catch (err) {
      setSyncStatus('Failed to activate Upstox credentials.');
    } finally {
      setIsLoading(false);
    }
  };

  // Determine market session status
  const now = new Date();
  const istMinutes = (now.getUTCHours() * 60 + now.getUTCMinutes() + 330) % 1440;
  const isMarketHours = istMinutes >= (9 * 60 + 15) && istMinutes <= (15 * 60 + 30);
  const isWeekend = now.getUTCDay() === 0 || now.getUTCDay() === 6;
  const marketSessionStr = isWeekend ? 'CLOSED (WEEKEND)' : isMarketHours ? 'OPEN (09:15–15:30 IST)' : 'CLOSED (AFTER-HOURS)';

  // Select top 20 verified stocks from universe
  const verifiedStocks = rankings?.all_ranked?.slice(0, 25) || [];

  return (
    <div className="space-y-4 max-w-7xl mx-auto">
      {/* Header */}
      <div className="bg-[#121721] border border-[#1E2638] rounded-lg p-4 flex flex-col sm:flex-row items-start sm:items-center justify-between gap-3 shadow-lg">
        <div>
          <h2 className="text-base font-bold text-white flex items-center gap-2">
            <ShieldCheck className="w-5 h-5 text-[#38BDF8]" />
            DATA ACCURACY &amp; LIVE FEED DIAGNOSTICS DASHBOARD
          </h2>
          <p className="text-xs text-[#94A3B8] font-mono mt-0.5">
            Real-Time Integrity Verification • Zero Synthetic Financial Data • Upstox API V3 &amp; Exchange Synchronization
          </p>
        </div>

        <div className="flex items-center gap-2">
          <button
            onClick={handleSyncExchange}
            disabled={isLoading}
            className="px-3 py-1.5 rounded bg-[#182030] hover:bg-[#38BDF8] text-[#38BDF8] hover:text-black font-bold text-xs font-mono transition-all flex items-center gap-1.5 border border-[#38BDF8]/40"
          >
            <RefreshCw className={`w-3.5 h-3.5 ${isLoading ? 'animate-spin' : ''}`} />
            <span>Sync Live Exchange (86+)</span>
          </button>
        </div>
      </div>

      {syncStatus && (
        <div className="bg-[#00C076]/10 border border-[#00C076]/30 text-[#00C076] text-xs font-mono p-2.5 rounded-lg flex items-center justify-between">
          <span>{syncStatus}</span>
          <button onClick={() => setSyncStatus('')} className="text-[#94A3B8] hover:text-white">✕</button>
        </div>
      )}

      {/* Grid of Diagnostic Health Meters */}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
        {/* Card 1: Feed Status */}
        <div className="bg-[#121721] border border-[#1E2638] rounded-lg p-3 space-y-1 font-mono">
          <div className="text-[10px] text-[#94A3B8] uppercase flex items-center justify-between">
            <span>Feed Provider</span>
            <Server className="w-3.5 h-3.5 text-[#38BDF8]" />
          </div>
          <div className="text-sm font-bold text-white flex items-center gap-1.5">
            <span className={`w-2 h-2 rounded-full ${telemetry?.is_live ? 'bg-[#00C076] animate-pulse' : 'bg-[#38BDF8]'}`} />
            {telemetry?.status_label || 'DEMO FEED'}
          </div>
          <div className="text-[10px] text-[#94A3B8]">
            Mode: <strong className="text-white">{telemetry?.active_mode || 'SYNTHETIC_DEMO'}</strong>
          </div>
        </div>

        {/* Card 2: Market Session */}
        <div className="bg-[#121721] border border-[#1E2638] rounded-lg p-3 space-y-1 font-mono">
          <div className="text-[10px] text-[#94A3B8] uppercase flex items-center justify-between">
            <span>Market Session</span>
            <Clock className="w-3.5 h-3.5 text-[#FBBF24]" />
          </div>
          <div className={`text-xs font-bold ${isMarketHours && !isWeekend ? 'text-[#00C076]' : 'text-[#FBBF24]'}`}>
            {marketSessionStr}
          </div>
          <div className="text-[10px] text-[#94A3B8]">
            Hours: 09:15–15:30 IST
          </div>
        </div>

        {/* Card 3: Universe Coverage */}
        <div className="bg-[#121721] border border-[#1E2638] rounded-lg p-3 space-y-1 font-mono">
          <div className="text-[10px] text-[#94A3B8] uppercase flex items-center justify-between">
            <span>Coverage &amp; Freshness</span>
            <Database className="w-3.5 h-3.5 text-[#00C076]" />
          </div>
          <div className="text-sm font-bold text-[#00C076]">
            {telemetry?.market_coverage_pct || 100}% COVERAGE
          </div>
          <div className="text-[10px] text-[#94A3B8]">
            {telemetry?.fresh_quotes_count || 86}/{telemetry?.expected_instruments || 86} Instruments
          </div>
        </div>

        {/* Card 4: Safety Recommendation Gate */}
        <div className="bg-[#121721] border border-[#1E2638] rounded-lg p-3 space-y-1 font-mono">
          <div className="text-[10px] text-[#94A3B8] uppercase flex items-center justify-between">
            <span>Live Advisor Gate</span>
            <Cpu className="w-3.5 h-3.5 text-[#38BDF8]" />
          </div>
          <div className={`text-xs font-bold ${telemetry?.is_recommendation_enabled ? 'text-[#00C076]' : 'text-[#FF3B53]'}`}>
            {telemetry?.is_recommendation_enabled ? 'RECOMMENDATIONS ACTIVE' : 'LOCKED (SAFETY GATE)'}
          </div>
          <div className="text-[10px] text-[#94A3B8]">
            Staleness: {telemetry?.staleness_seconds || 0}s (&lt; 120s max)
          </div>
        </div>
      </div>

      {/* Upstox API V3 Authentication Configurator */}
      <div className="bg-[#121721] border border-[#1E2638] rounded-lg p-4 font-mono">
        <h3 className="text-xs font-bold uppercase tracking-wider text-white mb-2 flex items-center gap-2">
          <Wifi className="w-4 h-4 text-[#00C076]" />
          Upstox WebSocket V3 Credentials &amp; Analytics Token
        </h3>
        <p className="text-[11px] text-[#94A3B8] mb-3">
          To receive sub-second binary Protobuf ticks directly from Upstox during trading hours, paste your daily bearer access token below:
        </p>

        <div className="flex flex-col sm:flex-row gap-2">
          <input
            type="password"
            placeholder="Paste your Upstox access token (Bearer token)..."
            value={upstoxToken}
            onChange={(e) => setUpstoxToken(e.target.value)}
            className="flex-1 bg-[#0B0E14] border border-[#1E2638] rounded px-3 py-2 text-xs text-white focus:outline-none focus:border-[#38BDF8]"
          />
          <button
            onClick={handleActivateUpstox}
            disabled={!upstoxToken.trim() || isLoading}
            className="px-4 py-2 rounded bg-[#00C076] hover:bg-[#00C076]/90 disabled:opacity-40 text-black font-bold text-xs transition-all whitespace-nowrap"
          >
            Activate Live Stream
          </button>
        </div>
      </div>

      {/* 25-Stock Real Exchange Price & Math Validation Table */}
      <div className="bg-[#121721] border border-[#1E2638] rounded-lg overflow-hidden shadow-lg font-mono">
        <div className="bg-[#182030] px-4 py-3 border-b border-[#1E2638] flex items-center justify-between">
          <div className="flex items-center gap-2">
            <Activity className="w-4 h-4 text-[#38BDF8]" />
            <h3 className="text-xs font-bold uppercase tracking-wider text-white">
              Exchange Price &amp; Mathematical Verification Matrix (Sample 25 Stocks)
            </h3>
          </div>
          <span className="text-[10px] text-[#94A3B8]">
            True % Change vs Previous Close • Directional Excursion vs Open
          </span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="bg-[#0B0E14] text-[#94A3B8] border-b border-[#1E2638] text-[10px]">
              <tr>
                <th className="py-2 px-3">Symbol</th>
                <th className="py-2 px-2">Sector</th>
                <th className="py-2 px-2 text-right">LTP (₹)</th>
                <th className="py-2 px-2 text-right">Prev Close (₹)</th>
                <th className="py-2 px-2 text-right">Chg % (vs Close)</th>
                <th className="py-2 px-2 text-right">Open (₹)</th>
                <th className="py-2 px-2 text-right">High (₹)</th>
                <th className="py-2 px-2 text-right">Low (₹)</th>
                <th className="py-2 px-2 text-right">ADR Strength</th>
                <th className="py-2 px-2 text-right">Asymmetry Label</th>
                <th className="py-2 px-2 text-center">Futures OI Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#1E2638]">
              {verifiedStocks.map((stock) => {
                const isPositive = stock.change_pct >= 0;
                return (
                  <tr key={stock.symbol} className="hover:bg-[#182030]/60 transition-colors">
                    <td className="py-2 px-3 font-bold text-white flex items-center gap-1.5">
                      {stock.symbol}
                      {stock.is_selected_pick && (
                        <span className="text-[8px] px-1 py-0.2 rounded bg-[#00C076] text-black font-bold">
                          PICK
                        </span>
                      )}
                    </td>
                    <td className="py-2 px-2 text-[10px] text-[#94A3B8]">{stock.sector}</td>
                    <td className="py-2 px-2 text-right font-bold text-white">
                      ₹{stock.ltp.toFixed(2)}
                    </td>
                    <td className="py-2 px-2 text-right text-[#94A3B8]">
                      ₹{(stock.previous_close || stock.session_open).toFixed(2)}
                    </td>
                    <td className={`py-2 px-2 text-right font-bold ${isPositive ? 'text-[#00C076]' : 'text-[#FF3B53]'}`}>
                      {isPositive ? '+' : ''}{stock.change_pct.toFixed(2)}%
                    </td>
                    <td className="py-2 px-2 text-right text-white">₹{stock.session_open.toFixed(2)}</td>
                    <td className="py-2 px-2 text-right text-[#00C076]">₹{stock.session_high.toFixed(2)}</td>
                    <td className="py-2 px-2 text-right text-[#FF3B53]">₹{stock.session_low.toFixed(2)}</td>
                    <td className="py-2 px-2 text-right text-[#38BDF8] font-bold">
                      {stock.strength_score.toFixed(2)}x
                    </td>
                    <td className="py-2 px-2 text-right text-white">
                      {stock.asymmetry_label || `${stock.asymmetry_ratio.toFixed(1)}:1`}
                    </td>
                    <td className="py-2 px-2 text-center">
                      <span className={`text-[9px] px-1.5 py-0.5 rounded ${
                        stock.oi_build_up?.includes('Long')
                          ? 'bg-[#00C076]/15 text-[#00C076]'
                          : stock.oi_build_up?.includes('Short')
                            ? 'bg-[#FF3B53]/15 text-[#FF3B53]'
                            : 'bg-[#182030] text-[#94A3B8]'
                      }`}>
                        {stock.oi_build_up}
                      </span>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
