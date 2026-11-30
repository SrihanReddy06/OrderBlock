'use client';

import React, { useEffect, useState } from 'react';
import { api } from '@/lib/api';
import { MarketXRayData, SectorDrillDownResult } from '@/types';
import {
  BarChart2,
  TrendingUp,
  TrendingDown,
  Layers,
  ShieldCheck,
  AlertTriangle,
  Compass,
  ArrowRight,
  X,
  CheckCircle,
  HelpCircle,
  Activity
} from 'lucide-react';

interface MarketXRayViewProps {
  onSelectStockForAdvisor?: (symbol: string) => void;
  userCapital?: number;
}

export const MarketXRayView: React.FC<MarketXRayViewProps> = ({
  onSelectStockForAdvisor,
  userCapital = 1000
}) => {
  const [xray, setXray] = useState<MarketXRayData | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [selectedSector, setSelectedSector] = useState<string | null>(null);
  const [drillDown, setDrillDown] = useState<SectorDrillDownResult | null>(null);
  const [drillLoading, setDrillLoading] = useState<boolean>(false);

  useEffect(() => {
    api.getMarketXRay()
      .then((data) => {
        setXray(data);
        setLoading(false);
      })
      .catch((err) => {
        console.error('Failed to load Market X-Ray', err);
        setLoading(false);
      });
  }, []);

  const handleOpenSectorDrillDown = async (sectorName: string) => {
    setSelectedSector(sectorName);
    setDrillLoading(true);
    try {
      const res = await api.getSectorDrillDown(sectorName, userCapital);
      setDrillDown(res);
    } catch (err) {
      console.error('Failed to load sector drill-down', err);
    } finally {
      setDrillLoading(false);
    }
  };

  if (loading || !xray) {
    return (
      <div className="bg-[#121721] border border-[#1E2638] rounded-xl p-8 text-center text-xs font-mono text-[#94A3B8]">
        Evaluating whole-market breadth and sector flow telemetry...
      </div>
    );
  }

  const regime = xray.regime || {
    market_regime: 'RANGE_BOUND',
    regime_label: 'Range-Bound / Neutral Consolidation',
    breadth_pct: 50.0,
    advance_decline_ratio: 1.0,
    advancing_count: xray.advancing_count,
    declining_count: xray.declining_count,
    choppy_count: xray.choppy_count,
    volatility_score: 3.2,
    is_long_favorable: true,
    supporting_evidence: ['Balanced participation across universe.'],
    risk_conditions: 'Moderate risk. Trade only top-ranked stocks with confirmed order block support.'
  };

  const buckets = [
    { label: '> +3.0%', count: xray.bucket_gt_3, color: 'bg-[#00C076]', text: 'text-[#00C076]' },
    { label: '+1.0% to +3.0%', count: xray.bucket_1_to_3, color: 'bg-[#00C076]/70', text: 'text-[#00C076]' },
    { label: '0.0% to +1.0%', count: xray.bucket_0_to_1, color: 'bg-[#00C076]/40', text: 'text-[#00C076]' },
    { label: '0.0% to -1.0%', count: xray.bucket_0_to_minus_1, color: 'bg-[#FF3B53]/40', text: 'text-[#FF3B53]' },
    { label: '-1.0% to -3.0%', count: xray.bucket_minus_1_to_minus_3, color: 'bg-[#FF3B53]/70', text: 'text-[#FF3B53]' },
    { label: '< -3.0%', count: xray.bucket_lt_minus_3, color: 'bg-[#FF3B53]', text: 'text-[#FF3B53]' },
  ];

  return (
    <div className="space-y-4">
      {/* Institutional Market Regime Assessment Card */}
      <div className="bg-[#121721] border border-[#1E2638] rounded-xl p-5 shadow-xl space-y-4">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-3 border-b border-[#1E2638] pb-4">
          <div>
            <div className="flex items-center gap-2 mb-1">
              <Compass className="w-5 h-5 text-[#38BDF8]" />
              <h2 className="text-sm font-bold text-white uppercase tracking-wider">
                Market Regime Classification &amp; Breadth Assessment
              </h2>
            </div>
            <p className="text-xs text-[#94A3B8]">
              Automated market condition evaluation feeding into the Personal Trade Advisor. Never trades long when breadth is collapsing.
            </p>
          </div>

          <div className="flex items-center gap-2">
            <span
              className={`px-3 py-1.5 rounded-lg font-bold text-xs font-mono uppercase tracking-wider border ${
                regime.is_long_favorable
                  ? 'bg-[#00C076]/15 border-[#00C076] text-[#00C076]'
                  : 'bg-[#FF3B53]/15 border-[#FF3B53] text-[#FF3B53]'
              }`}
            >
              {regime.regime_label}
            </span>
          </div>
        </div>

        {/* Regime Metrics Strip */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 font-mono text-xs">
          <div className="bg-[#0B0E14] p-3 rounded-lg border border-[#1E2638]">
            <span className="text-[10px] text-[#94A3B8] block">MARKET BREADTH</span>
            <span className="text-base font-bold text-white">{regime.breadth_pct}% Advances</span>
            <div className="w-full bg-[#182030] h-1.5 rounded overflow-hidden mt-1.5">
              <div className="h-full bg-[#00C076]" style={{ width: `${regime.breadth_pct}%` }} />
            </div>
          </div>
          <div className="bg-[#0B0E14] p-3 rounded-lg border border-[#1E2638]">
            <span className="text-[10px] text-[#94A3B8] block">ADVANCE / DECLINE RATIO</span>
            <span className="text-base font-bold text-[#38BDF8]">{regime.advance_decline_ratio}:1</span>
            <span className="text-[9px] text-[#94A3B8] block mt-0.5">{xray.advancing_count} Adv / {xray.declining_count} Dec</span>
          </div>
          <div className="bg-[#0B0E14] p-3 rounded-lg border border-[#1E2638]">
            <span className="text-[10px] text-[#94A3B8] block">VOLATILITY DISPERSION</span>
            <span className="text-base font-bold text-[#FBBF24]">{regime.volatility_score} / 10.0</span>
            <span className="text-[9px] text-[#94A3B8] block mt-0.5">{xray.choppy_count} Choppy Equities</span>
          </div>
          <div className="bg-[#0B0E14] p-3 rounded-lg border border-[#1E2638]">
            <span className="text-[10px] text-[#94A3B8] block">LONG SETUP STATUS</span>
            <span className={`text-base font-bold ${regime.is_long_favorable ? 'text-[#00C076]' : 'text-[#FF3B53]'}`}>
              {regime.is_long_favorable ? 'FAVORABLE' : 'UNFAVORABLE'}
            </span>
            <span className="text-[9px] text-[#94A3B8] block mt-0.5">Advisor Gate Active</span>
          </div>
        </div>

        {/* Supporting Evidence & Plain-English Explanation */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs bg-[#0B0E14] p-3.5 rounded-lg border border-[#1E2638]">
          <div>
            <span className="text-[11px] font-bold text-[#38BDF8] uppercase tracking-wider block mb-1.5 font-mono">
              Market Supporting Evidence:
            </span>
            <ul className="space-y-1 text-[#CBD5E1] text-[11px]">
              {regime.supporting_evidence.map((ev, idx) => (
                <li key={idx} className="flex items-start gap-1.5">
                  <span className="text-[#00C076] font-bold">•</span>
                  <span>{ev}</span>
                </li>
              ))}
            </ul>
          </div>
          <div>
            <span className="text-[11px] font-bold text-[#FBBF24] uppercase tracking-wider block mb-1.5 font-mono">
              Actionable Risk Conditions:
            </span>
            <p className="text-[#CBD5E1] text-[11px] leading-relaxed">
              {regime.risk_conditions}
            </p>
          </div>
        </div>
      </div>

      {/* Distribution Histogram */}
      <div className="bg-[#121721] border border-[#1E2638] rounded-xl p-4">
        <h3 className="text-xs font-bold uppercase tracking-wider text-white mb-3 flex items-center gap-2 font-mono">
          <BarChart2 className="w-4 h-4 text-[#38BDF8]" />
          Whole-Market Percentage Movement Distribution (Relative to Previous Close)
        </h3>

        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-6 gap-2">
          {buckets.map((b) => (
            <div key={b.label} className="bg-[#0B0E14] border border-[#1E2638] rounded-lg p-2.5 text-center font-mono">
              <div className="text-[10px] text-[#94A3B8]">{b.label}</div>
              <div className={`text-base font-black ${b.text} my-1`}>{b.count}</div>
              <div className="w-full bg-[#182030] h-1.5 rounded overflow-hidden">
                <div
                  className={`h-full ${b.color}`}
                  style={{ width: `${Math.min(100, (b.count / Math.max(1, xray.total_universe)) * 300)}%` }}
                />
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Sector Flow & Interactive Drill-Down Table */}
      <div className="bg-[#121721] border border-[#1E2638] rounded-xl overflow-hidden shadow-xl">
        <div className="bg-[#182030] px-4 py-3 border-b border-[#1E2638] flex flex-col sm:flex-row sm:items-center justify-between gap-2">
          <div>
            <h3 className="text-xs font-bold uppercase tracking-wider text-white flex items-center gap-2 font-mono">
              <Layers className="w-4 h-4 text-[#00C076]" />
              Sector Flow &amp; Actionable Stock Selection
            </h3>
            <p className="text-[11px] text-[#94A3B8]">
              Click any sector row to view leading stocks, affordable setups for your capital, and rejection reasons.
            </p>
          </div>
          <span className="text-[10px] font-mono text-[#38BDF8]">Interactive Drill-Down Active</span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs font-mono">
            <thead className="bg-[#0B0E14] text-[#94A3B8] border-b border-[#1E2638] text-[10px]">
              <tr>
                <th className="py-2.5 px-3">Sector</th>
                <th className="py-2.5 px-2 text-center">Universe</th>
                <th className="py-2.5 px-2 text-center">Adv / Dec</th>
                <th className="py-2.5 px-2 text-right">Avg Change %</th>
                <th className="py-2.5 px-2 text-right">Relative Strength</th>
                <th className="py-2.5 px-3 text-center">Sector Flow</th>
                <th className="py-2.5 px-3 text-center">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#1E2638]">
              {xray.sector_flows.map((sec) => (
                <tr
                  key={sec.sector}
                  onClick={() => handleOpenSectorDrillDown(sec.sector)}
                  className="hover:bg-[#182030] cursor-pointer transition-colors group"
                >
                  <td className="py-2.5 px-3 font-bold text-white group-hover:text-[#38BDF8] flex items-center gap-1.5">
                    <span>{sec.sector}</span>
                  </td>
                  <td className="py-2.5 px-2 text-center text-[#94A3B8]">{sec.stock_count}</td>
                  <td className="py-2.5 px-2 text-center">
                    <span className="text-[#00C076] font-bold">{sec.advancing_count}</span>
                    <span className="text-[#94A3B8]"> / </span>
                    <span className="text-[#FF3B53] font-bold">{sec.declining_count}</span>
                  </td>
                  <td
                    className={`py-2.5 px-2 text-right font-bold ${
                      sec.average_change_pct >= 0 ? 'text-[#00C076]' : 'text-[#FF3B53]'
                    }`}
                  >
                    {sec.average_change_pct >= 0 ? '+' : ''}
                    {sec.average_change_pct.toFixed(2)}%
                  </td>
                  <td className="py-2.5 px-2 text-right text-[#38BDF8]">
                    {sec.relative_strength >= 0 ? '+' : ''}
                    {sec.relative_strength.toFixed(2)}%
                  </td>
                  <td className="py-2.5 px-3 text-center">
                    <span
                      className={`text-[9px] px-2 py-0.5 rounded font-bold ${
                        sec.dominant_flow === 'LEADING'
                          ? 'bg-[#00C076]/20 text-[#00C076] border border-[#00C076]/40'
                          : sec.dominant_flow === 'LAGGING'
                          ? 'bg-[#FF3B53]/20 text-[#FF3B53] border border-[#FF3B53]/40'
                          : 'bg-[#182030] text-[#94A3B8]'
                      }`}
                    >
                      {sec.dominant_flow}
                    </span>
                  </td>
                  <td className="py-2.5 px-3 text-center">
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        handleOpenSectorDrillDown(sec.sector);
                      }}
                      className="text-[10px] px-2 py-1 rounded bg-[#182030] group-hover:bg-[#38BDF8] group-hover:text-black text-[#38BDF8] font-bold transition-all"
                    >
                      Inspect Stocks
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Sector Drill-Down Modal */}
      {selectedSector && (
        <div className="fixed inset-0 z-50 bg-black/80 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-[#121721] border border-[#1E2638] rounded-2xl max-w-2xl w-full p-6 shadow-2xl relative max-h-[85vh] flex flex-col space-y-4">
            <button
              onClick={() => setSelectedSector(null)}
              className="absolute top-4 right-4 text-[#94A3B8] hover:text-white p-1 rounded hover:bg-[#182030]"
            >
              <X className="w-5 h-5" />
            </button>

            <div>
              <span className="text-[10px] font-mono text-[#38BDF8] uppercase tracking-wider block">
                Sector Stock Selection Analysis
              </span>
              <h3 className="text-lg font-black text-white mt-0.5 flex items-center gap-2">
                <span>{selectedSector} SECTOR</span>
                {drillDown && (
                  <span
                    className={`text-[10px] px-2 py-0.5 rounded font-bold ${
                      drillDown.dominant_flow === 'LEADING'
                        ? 'bg-[#00C076]/20 text-[#00C076]'
                        : 'bg-[#182030] text-[#94A3B8]'
                    }`}
                  >
                    {drillDown.dominant_flow}
                  </span>
                )}
              </h3>
              <p className="text-xs text-[#94A3B8]">
                Evaluated for user capital of ₹{userCapital}. Shows affordable setups, confirmed Order Blocks, and rejection reasons.
              </p>
            </div>

            {drillLoading ? (
              <div className="py-8 text-center text-xs font-mono text-[#94A3B8]">
                Scanning stocks in {selectedSector}...
              </div>
            ) : drillDown ? (
              <div className="flex-1 overflow-y-auto space-y-4 pr-1 text-xs font-mono">
                {/* Affordable Valid Setups */}
                <div>
                  <span className="text-[11px] font-bold text-[#00C076] uppercase tracking-wider block mb-2">
                    Affordable Valid Setups (≤ ₹{userCapital}):
                  </span>
                  {drillDown.affordable_candidates.length > 0 ? (
                    <div className="space-y-1.5">
                      {drillDown.affordable_candidates.map((stock) => (
                        <div
                          key={stock.symbol}
                          className="flex items-center justify-between p-3 rounded-lg bg-[#0B0E14] border border-[#00C076]/30 hover:border-[#00C076] transition-all"
                        >
                          <div>
                            <span className="font-bold text-white text-sm">{stock.symbol}</span>
                            <span className="text-[11px] text-[#94A3B8] block">{stock.company_name}</span>
                            <span className="text-[10px] text-[#00C076]">✓ Confirmed Order Block</span>
                          </div>
                          <div className="text-right flex items-center gap-3">
                            <div>
                              <span className="font-bold text-white text-sm">₹{stock.ltp.toFixed(2)}</span>
                              <span className={`text-[10px] block ${stock.change_pct >= 0 ? 'text-[#00C076]' : 'text-[#FF3B53]'}`}>
                                {stock.change_pct >= 0 ? '+' : ''}{stock.change_pct.toFixed(2)}%
                              </span>
                            </div>
                            {onSelectStockForAdvisor && (
                              <button
                                onClick={() => {
                                  onSelectStockForAdvisor(stock.symbol);
                                  setSelectedSector(null);
                                }}
                                className="px-3 py-1.5 rounded bg-[#00C076] hover:bg-[#00C076]/90 text-black font-bold text-[10px] flex items-center gap-1 shadow-sm"
                              >
                                <span>Analyze in Advisor</span>
                                <ArrowRight className="w-3 h-3" />
                              </button>
                            )}
                          </div>
                        </div>
                      ))}
                    </div>
                  ) : (
                    <div className="p-3 rounded-lg bg-[#0B0E14] border border-[#1E2638] text-[11px] text-[#94A3B8]">
                      No stocks in {selectedSector} currently qualify as affordable (≤ ₹{userCapital}) with an active Order Block.
                    </div>
                  )}
                </div>

                {/* Rejected Candidates & Explanations */}
                <div>
                  <span className="text-[11px] font-bold text-[#FBBF24] uppercase tracking-wider block mb-2">
                    Disqualified Candidates &amp; Explanations:
                  </span>
                  <div className="space-y-1.5 max-h-48 overflow-y-auto">
                    {drillDown.rejected_candidates.map((stock) => (
                      <div
                        key={stock.symbol}
                        className="flex items-center justify-between p-2 rounded bg-[#0B0E14] border border-[#1E2638] text-[11px]"
                      >
                        <div>
                          <span className="font-bold text-white">{stock.symbol}</span>
                          <span className="text-[10px] text-[#FF3B53] block">{stock.rejection_reason}</span>
                        </div>
                        <div className="text-right">
                          <span className="text-white">₹{stock.ltp.toFixed(2)}</span>
                          <span className="text-[10px] text-[#94A3B8] block">{stock.dominant_direction}</span>
                        </div>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            ) : null}
          </div>
        </div>
      )}
    </div>
  );
};
