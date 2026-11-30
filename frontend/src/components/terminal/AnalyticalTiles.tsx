'use client';

import React from 'react';
import { RankedStock } from '@/types';
import { TrendingUp, TrendingDown, Eye, AlertTriangle, Radio } from 'lucide-react';

interface AnalyticalTilesProps {
  bullishTop20: RankedStock[];
  bearishTop20: RankedStock[];
  hoveredSymbol: string | null;
  onHoverSymbol: (symbol: string | null) => void;
  onSelectStock: (symbol: string) => void;
}

export const AnalyticalTiles: React.FC<AnalyticalTilesProps> = ({
  bullishTop20,
  bearishTop20,
  hoveredSymbol,
  onHoverSymbol,
  onSelectStock,
}) => {
  // Render genuine sparkline SVG from actual completed candle closes
  const renderRealSparkline = (points?: number[], isBull = true) => {
    if (!points || points.length < 2) {
      return (
        <span className="text-[8px] text-[#94A3B8] font-mono italic">
          No multi-bar data
        </span>
      );
    }

    const minVal = Math.min(...points);
    const maxVal = Math.max(...points);
    const range = Math.max(0.01, maxVal - minVal);
    const width = 42;
    const height = 16;

    const coords = points.map((p, idx) => {
      const x = (idx / (points.length - 1)) * width;
      const y = height - ((p - minVal) / range) * (height - 4) - 2;
      return `${x.toFixed(1)},${y.toFixed(1)}`;
    }).join(' ');

    const strokeColor = isBull ? '#00C076' : '#FF3B53';
    const lastCoord = coords.split(' ').slice(-1)[0].split(',');

    return (
      <svg width={width} height={height} className="overflow-visible">
        <polyline
          fill="none"
          stroke={strokeColor}
          strokeWidth="1.2"
          points={coords}
        />
        <circle
          cx={lastCoord[0]}
          cy={lastCoord[1]}
          r="1.8"
          fill={strokeColor}
        />
      </svg>
    );
  };

  const renderStockMatrixCell = (stock: RankedStock, isBullish: boolean) => {
    const isHovered = hoveredSymbol === stock.symbol;
    const isPick = stock.is_selected_pick;

    return (
      <div
        key={stock.symbol}
        onMouseEnter={() => onHoverSymbol(stock.symbol)}
        onMouseLeave={() => onHoverSymbol(null)}
        onClick={() => onSelectStock(stock.symbol)}
        className={`p-2 rounded border cursor-pointer transition-all duration-150 flex flex-col justify-between gap-1 text-xs font-mono select-none ${
          isHovered
            ? 'bg-[#182030] border-[#38BDF8] ring-1 ring-[#38BDF8]/60 shadow-md scale-[1.01] z-10'
            : isPick
              ? isBullish
                ? 'bg-[#0B0E14] border-[#00C076]/60 hover:border-[#00C076]'
                : 'bg-[#0B0E14] border-[#FF3B53]/60 hover:border-[#FF3B53]'
              : 'bg-[#0B0E14]/90 border-[#1E2638] hover:border-[#38BDF8]/50 hover:bg-[#182030]/50'
        }`}
      >
        {/* Row 1: Rank, Symbol, Sector, Event Risk */}
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-1.5 min-w-0">
            <span className="text-[9px] font-bold text-[#94A3B8] w-3.5">
              #{stock.rank_in_direction || '-'}
            </span>
            <span className={`font-bold text-[11px] truncate ${isHovered ? 'text-[#38BDF8]' : 'text-white'}`}>
              {stock.symbol}
            </span>
            {isPick && (
              <span className={`text-[8px] px-1 py-0.2 rounded font-bold ${isBullish ? 'bg-[#00C076] text-black' : 'bg-[#FF3B53] text-white'}`}>
                PICK
              </span>
            )}
            {stock.has_event_today && (
              <span title="Earnings/Corporate Event Today">
                <AlertTriangle className="w-3 h-3 text-[#FBBF24]" />
              </span>
            )}
          </div>

          <span className="text-[8px] text-[#94A3B8] px-1 rounded bg-[#182030] truncate max-w-[70px]">
            {stock.sector}
          </span>
        </div>

        {/* Row 2: Price, Genuine % Change vs Prev Close, Real Sparkline */}
        <div className="flex items-center justify-between pt-0.5">
          <div className="flex items-baseline gap-1">
            <span className="text-white font-medium text-[11px]">₹{stock.ltp.toFixed(2)}</span>
            <span
              className={`font-bold text-[10px] ${
                stock.change_pct >= 0 ? 'text-[#00C076]' : 'text-[#FF3B53]'
              }`}
            >
              {stock.change_pct >= 0 ? '+' : ''}
              {stock.change_pct}%
            </span>
          </div>

          <div className="flex-shrink-0">
            {renderRealSparkline(stock.sparkline, isBullish)}
          </div>
        </div>

        {/* Row 3: Strength Score, Asymmetry Label, Actual Futures OI Status */}
        <div className="flex items-center justify-between text-[8px] text-[#94A3B8] pt-1 border-t border-[#1E2638]/60">
          <span className={isBullish ? 'text-[#00C076] font-bold' : 'text-[#FF3B53] font-bold'}>
            {stock.strength_score.toFixed(2)}x ADR
          </span>
          <span className="text-white">
            {stock.asymmetry_label || `${stock.asymmetry_ratio.toFixed(1)}:1`}
          </span>
          <span
            className={`px-1 rounded ${
              stock.oi_build_up?.includes('Long')
                ? 'bg-[#00C076]/15 text-[#00C076]'
                : stock.oi_build_up?.includes('Short')
                  ? 'bg-[#FF3B53]/15 text-[#FF3B53]'
                  : 'bg-[#182030] text-[#94A3B8]'
            }`}
          >
            {stock.oi_build_up}
          </span>
        </div>
      </div>
    );
  };

  return (
    <div className="bg-[#121721] border border-[#1E2638] rounded-lg p-3 flex flex-col h-full shadow-lg">
      {/* Header */}
      <div className="flex items-center justify-between pb-2 border-b border-[#1E2638] mb-2">
        <div className="flex items-center gap-2">
          <TrendingUp className="w-4 h-4 text-[#00C076]" />
          <div>
            <h2 className="text-xs font-bold uppercase tracking-wider text-white flex items-center gap-1.5">
              Ranking Matrix
              <span className="text-[10px] px-1.5 py-0.2 rounded bg-[#182030] text-[#00C076] font-mono border border-[#1E2638]">
                2D COMPACT
              </span>
            </h2>
            <div className="text-[10px] text-[#94A3B8]">True % Change vs Previous Close • Actual Futures OI</div>
          </div>
        </div>
        <span className="text-[10px] font-mono text-[#94A3B8]">20 Bull / 20 Bear</span>
      </div>

      {/* Two Vertically Stacked 2D Matrices */}
      <div className="flex-1 flex flex-col gap-3 min-h-[380px] overflow-hidden">
        {/* Upper Bullish 2D Grid */}
        <div className="flex-1 flex flex-col min-h-0 bg-[#0B0E14]/40 rounded border border-[#00C076]/20 p-2">
          <div className="flex items-center justify-between mb-1.5 pb-1 border-b border-[#00C076]/20">
            <span className="text-[11px] font-bold uppercase text-[#00C076] flex items-center gap-1">
              <TrendingUp className="w-3.5 h-3.5" /> Bullish Contenders ({bullishTop20.length})
            </span>
            <span className="text-[9px] text-[#94A3B8] font-mono">Ranked by ADR Strength</span>
          </div>

          <div className="flex-1 overflow-y-auto pr-1 max-h-[220px]">
            {bullishTop20.length === 0 ? (
              <div className="text-xs text-[#94A3B8] text-center py-4 font-mono">
                No bullish candidates satisfy 2:1 asymmetry hurdle today
              </div>
            ) : (
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-1.5">
                {bullishTop20.map((stock) => renderStockMatrixCell(stock, true))}
              </div>
            )}
          </div>
        </div>

        {/* Lower Bearish 2D Grid */}
        <div className="flex-1 flex flex-col min-h-0 bg-[#0B0E14]/40 rounded border border-[#FF3B53]/20 p-2">
          <div className="flex items-center justify-between mb-1.5 pb-1 border-b border-[#FF3B53]/20">
            <span className="text-[11px] font-bold uppercase text-[#FF3B53] flex items-center gap-1">
              <TrendingDown className="w-3.5 h-3.5" /> Bearish Contenders ({bearishTop20.length})
            </span>
            <span className="text-[9px] text-[#94A3B8] font-mono">Ranked by ADR Strength</span>
          </div>

          <div className="flex-1 overflow-y-auto pr-1 max-h-[220px]">
            {bearishTop20.length === 0 ? (
              <div className="text-xs text-[#94A3B8] text-center py-4 font-mono">
                No bearish candidates satisfy 2:1 asymmetry hurdle today
              </div>
            ) : (
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-1.5">
                {bearishTop20.map((stock) => renderStockMatrixCell(stock, false))}
              </div>
            )}
          </div>
        </div>
      </div>

      {/* Footer */}
      <div className="mt-2 pt-2 border-t border-[#1E2638] flex items-center justify-between text-[10px] font-mono text-[#94A3B8]">
        <span>Hover tile to highlight left polyline</span>
        <span className="text-[#38BDF8] flex items-center gap-1">
          <Eye className="w-3 h-3" /> Click for Order Block
        </span>
      </div>
    </div>
  );
};
