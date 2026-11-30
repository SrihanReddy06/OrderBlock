'use client';

import React from 'react';
import { RankedStock } from '@/types';
import { TrendingUp, TrendingDown, Eye } from 'lucide-react';

interface TopBoardsProps {
  bullishTop20: RankedStock[];
  bearishTop20: RankedStock[];
  onSelectStock: (symbol: string) => void;
}

export const TopBoards: React.FC<TopBoardsProps> = ({
  bullishTop20,
  bearishTop20,
  onSelectStock,
}) => {
  return (
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
      {/* Bullish Board */}
      <div className="bg-[#121721] border border-[#1E2638] rounded-lg overflow-hidden flex flex-col">
        <div className="bg-[#182030] px-3 py-2 border-b border-[#1E2638] flex items-center justify-between">
          <div className="flex items-center gap-1.5">
            <TrendingUp className="w-4 h-4 text-[#00C076]" />
            <h3 className="text-xs font-bold uppercase tracking-wider text-white">
              Bullish Board (Top 20 Contenders)
            </h3>
          </div>
          <span className="text-[10px] font-mono text-[#94A3B8]">Dominant &gt; 2x Opposite Excursion</span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs font-mono">
            <thead className="bg-[#0B0E14] text-[#94A3B8] border-b border-[#1E2638] text-[10px]">
              <tr>
                <th className="py-1.5 px-2.5">#</th>
                <th className="py-1.5 px-2">Symbol</th>
                <th className="py-1.5 px-2">Sector</th>
                <th className="py-1.5 px-2 text-right">LTP (₹)</th>
                <th className="py-1.5 px-2 text-right">Chg %</th>
                <th className="py-1.5 px-2 text-right">Strength</th>
                <th className="py-1.5 px-2 text-right">Asymmetry</th>
                <th className="py-1.5 px-2 text-center">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#1E2638]">
              {bullishTop20.map((stock) => (
                <tr
                  key={stock.symbol}
                  onClick={() => onSelectStock(stock.symbol)}
                  className="hover:bg-[#182030]/60 cursor-pointer transition-colors"
                >
                  <td className="py-1.5 px-2.5 font-bold text-[#94A3B8]">{stock.rank_in_direction}</td>
                  <td className="py-1.5 px-2">
                    <div className="font-bold text-white flex items-center gap-1">
                      {stock.symbol}
                      {stock.is_selected_pick && (
                        <span className="text-[9px] px-1 py-0.2 rounded bg-[#00C076] text-black font-bold">
                          PICK
                        </span>
                      )}
                    </div>
                  </td>
                  <td className="py-1.5 px-2 text-[10px] text-[#94A3B8]">{stock.sector}</td>
                  <td className="py-1.5 px-2 text-right font-medium text-white">{stock.ltp.toFixed(2)}</td>
                  <td className="py-1.5 px-2 text-right text-[#00C076] font-bold">+{stock.change_pct}%</td>
                  <td className="py-1.5 px-2 text-right text-[#38BDF8]">{stock.strength_score.toFixed(2)}x</td>
                  <td className="py-1.5 px-2 text-right text-[#94A3B8]">{stock.asymmetry_ratio.toFixed(1)}:1</td>
                  <td className="py-1.5 px-2 text-center">
                    <button className="p-1 hover:text-[#38BDF8] text-[#94A3B8] transition-colors" title="Inspect Order Block">
                      <Eye className="w-3.5 h-3.5" />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Bearish Board */}
      <div className="bg-[#121721] border border-[#1E2638] rounded-lg overflow-hidden flex flex-col">
        <div className="bg-[#182030] px-3 py-2 border-b border-[#1E2638] flex items-center justify-between">
          <div className="flex items-center gap-1.5">
            <TrendingDown className="w-4 h-4 text-[#FF3B53]" />
            <h3 className="text-xs font-bold uppercase tracking-wider text-white">
              Bearish Board (Top 20 Contenders)
            </h3>
          </div>
          <span className="text-[10px] font-mono text-[#94A3B8]">Dominant &gt; 2x Opposite Excursion</span>
        </div>

        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs font-mono">
            <thead className="bg-[#0B0E14] text-[#94A3B8] border-b border-[#1E2638] text-[10px]">
              <tr>
                <th className="py-1.5 px-2.5">#</th>
                <th className="py-1.5 px-2">Symbol</th>
                <th className="py-1.5 px-2">Sector</th>
                <th className="py-1.5 px-2 text-right">LTP (₹)</th>
                <th className="py-1.5 px-2 text-right">Chg %</th>
                <th className="py-1.5 px-2 text-right">Strength</th>
                <th className="py-1.5 px-2 text-right">Asymmetry</th>
                <th className="py-1.5 px-2 text-center">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#1E2638]">
              {bearishTop20.map((stock) => (
                <tr
                  key={stock.symbol}
                  onClick={() => onSelectStock(stock.symbol)}
                  className="hover:bg-[#182030]/60 cursor-pointer transition-colors"
                >
                  <td className="py-1.5 px-2.5 font-bold text-[#94A3B8]">{stock.rank_in_direction}</td>
                  <td className="py-1.5 px-2">
                    <div className="font-bold text-white flex items-center gap-1">
                      {stock.symbol}
                      {stock.is_selected_pick && (
                        <span className="text-[9px] px-1 py-0.2 rounded bg-[#FF3B53] text-white font-bold">
                          PICK
                        </span>
                      )}
                    </div>
                  </td>
                  <td className="py-1.5 px-2 text-[10px] text-[#94A3B8]">{stock.sector}</td>
                  <td className="py-1.5 px-2 text-right font-medium text-white">{stock.ltp.toFixed(2)}</td>
                  <td className="py-1.5 px-2 text-right text-[#FF3B53] font-bold">{stock.change_pct}%</td>
                  <td className="py-1.5 px-2 text-right text-[#FF3B53]">{stock.strength_score.toFixed(2)}x</td>
                  <td className="py-1.5 px-2 text-right text-[#94A3B8]">{stock.asymmetry_ratio.toFixed(1)}:1</td>
                  <td className="py-1.5 px-2 text-center">
                    <button className="p-1 hover:text-[#38BDF8] text-[#94A3B8] transition-colors" title="Inspect Order Block">
                      <Eye className="w-3.5 h-3.5" />
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
