'use client';

import React from 'react';
import { RankedStock } from '@/types';
import { ShieldAlert, ArrowUpRight, ArrowDownRight, Target } from 'lucide-react';

interface PicksSpotlightProps {
  bullishPicks: RankedStock[];
  bearishPicks: RankedStock[];
  onSelectStock: (symbol: string) => void;
}

export const PicksSpotlight: React.FC<PicksSpotlightProps> = ({
  bullishPicks,
  bearishPicks,
  onSelectStock,
}) => {
  return (
    <div className="bg-[#121721] border border-[#1E2638] rounded-lg p-3">
      <div className="flex items-center justify-between mb-2">
        <h2 className="text-xs font-bold uppercase tracking-wider text-[#94A3B8] flex items-center gap-2">
          <Target className="w-4 h-4 text-[#38BDF8]" />
          Today's 6 Selected Picks (Sector-Diversified & Event-Filtered)
        </h2>
        <span className="text-[11px] font-mono text-[#94A3B8]">Rule: Max 1 per sector | Earnings excluded</span>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
        {/* Bullish 3 Picks */}
        <div className="space-y-1.5">
          <div className="text-[11px] font-semibold text-[#00C076] uppercase tracking-wide flex items-center gap-1">
            <ArrowUpRight className="w-3.5 h-3.5" /> 3 Bullish Selections
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
            {bullishPicks.map((stock) => (
              <div
                key={stock.symbol}
                onClick={() => onSelectStock(stock.symbol)}
                className="bg-[#0B0E14] border border-[#00C076]/30 hover:border-[#00C076] rounded p-2.5 cursor-pointer transition-all hover:scale-[1.01]"
              >
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold text-white font-mono">{stock.symbol}</span>
                  <span className="text-[10px] font-semibold px-1 rounded bg-[#00C076]/20 text-[#00C076]">
                    +{stock.change_pct}%
                  </span>
                </div>
                <div className="text-[10px] text-[#94A3B8] truncate">{stock.company_name}</div>
                <div className="mt-1 flex items-center justify-between text-[11px] font-mono">
                  <span className="text-white">₹{stock.ltp.toFixed(2)}</span>
                  <span className="text-[#38BDF8]">{stock.strength_score.toFixed(2)}x ADR</span>
                </div>
                <div className="mt-1 text-[9px] px-1 py-0.5 rounded bg-[#182030] text-[#94A3B8] inline-block font-mono">
                  {stock.sector}
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Bearish 3 Picks */}
        <div className="space-y-1.5">
          <div className="text-[11px] font-semibold text-[#FF3B53] uppercase tracking-wide flex items-center gap-1">
            <ArrowDownRight className="w-3.5 h-3.5" /> 3 Bearish Selections
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-2">
            {bearishPicks.map((stock) => (
              <div
                key={stock.symbol}
                onClick={() => onSelectStock(stock.symbol)}
                className="bg-[#0B0E14] border border-[#FF3B53]/30 hover:border-[#FF3B53] rounded p-2.5 cursor-pointer transition-all hover:scale-[1.01]"
              >
                <div className="flex items-center justify-between">
                  <span className="text-xs font-bold text-white font-mono">{stock.symbol}</span>
                  <span className="text-[10px] font-semibold px-1 rounded bg-[#FF3B53]/20 text-[#FF3B53]">
                    {stock.change_pct}%
                  </span>
                </div>
                <div className="text-[10px] text-[#94A3B8] truncate">{stock.company_name}</div>
                <div className="mt-1 flex items-center justify-between text-[11px] font-mono">
                  <span className="text-white">₹{stock.ltp.toFixed(2)}</span>
                  <span className="text-[#FF3B53]">{stock.strength_score.toFixed(2)}x ADR</span>
                </div>
                <div className="mt-1 text-[9px] px-1 py-0.5 rounded bg-[#182030] text-[#94A3B8] inline-block font-mono">
                  {stock.sector}
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </div>
  );
};
