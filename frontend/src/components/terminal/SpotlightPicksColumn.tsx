'use client';

import React, { useState, useEffect } from 'react';
import { RankedStock, OrderBlockZone, LiquidityLevelSet } from '@/types';
import { Target, ArrowUpRight, ArrowDownRight, Eye, Play, ShieldAlert, Sparkles, Layers } from 'lucide-react';
import { api } from '@/lib/api';

interface SpotlightPicksColumnProps {
  bullishPicks: RankedStock[];
  bearishPicks: RankedStock[];
  hoveredSymbol: string | null;
  onHoverSymbol: (symbol: string | null) => void;
  onSelectStock: (symbol: string) => void;
  onOpenAdvisor?: (symbol: string) => void;
}

interface SymbolStructureData {
  candles: Array<{ open: number; high: number; low: number; close: number; time: number }>;
  orderBlock?: OrderBlockZone;
  targetPrice?: number;
  slPrice?: number;
  riskReward?: number;
}

export const SpotlightPicksColumn: React.FC<SpotlightPicksColumnProps> = ({
  bullishPicks,
  bearishPicks,
  hoveredSymbol,
  onHoverSymbol,
  onSelectStock,
  onOpenAdvisor,
}) => {
  const [activeTab, setActiveTab] = useState<'ALL' | 'BULLISH' | 'BEARISH'>('ALL');
  const [structureCache, setStructureCache] = useState<Record<string, SymbolStructureData>>({});

  // Fetch genuine 5m candles and confirmed Order Blocks for displayed picks
  const allDisplayPicks = [...bullishPicks, ...bearishPicks];

  useEffect(() => {
    allDisplayPicks.forEach((stock) => {
      if (structureCache[stock.symbol]) return;

      Promise.all([
        api.getCandles(stock.symbol, '5m').catch(() => ({ candles: [] })),
        api.getOrderBlocks(stock.symbol).catch(() => ({ active_order_blocks: [], liquidity_levels: [] }))
      ]).then(([candleData, obData]) => {
        const rawCandles = candleData.candles || [];
        const activeOB = obData.active_order_blocks?.[0];
        const activeLevels: LiquidityLevelSet | undefined = obData.liquidity_levels?.[0];

        let target = undefined;
        let sl = activeOB?.invalidation_level;
        let rr = undefined;

        if (activeOB && activeLevels) {
          target = activeOB.ob_type === 'BULLISH' ? activeLevels.r2 : activeLevels.s2;
          const entryZ = activeOB.zone_entry_z;
          if (sl && target && Math.abs(entryZ - sl) > 0.05) {
            rr = roundTick(Math.abs(target - entryZ) / Math.abs(entryZ - sl), 0.1);
          }
        }

        setStructureCache((prev) => ({
          ...prev,
          [stock.symbol]: {
            candles: rawCandles.slice(-8), // Real last 8 completed candles
            orderBlock: activeOB,
            targetPrice: target,
            slPrice: sl,
            riskReward: rr
          }
        }));
      });
    });
  }, [allDisplayPicks.map((s) => s.symbol).join(',')]);

  function roundTick(val: number, tick: number = 0.05): number {
    return Math.round(val / tick) * tick;
  }

  // Render genuine mini candlestick chart using actual 5m bars
  const renderActualCandleChart = (stock: RankedStock, isBull: boolean) => {
    const data = structureCache[stock.symbol];
    const candles = data?.candles || [];
    const ob = data?.orderBlock;

    if (candles.length < 2) {
      return (
        <div className="bg-[#0B0E14] rounded border border-[#1E2638] p-2 text-center text-[10px] text-[#94A3B8] font-mono">
          Loading authentic 5m candles from exchange...
        </div>
      );
    }

    // Determine scale boundaries from real candle prices
    const minPrice = Math.min(...candles.map((c) => c.low), data?.slPrice || Infinity) * 0.998;
    const maxPrice = Math.max(...candles.map((c) => c.high), data?.targetPrice || -Infinity) * 1.002;
    const priceRange = Math.max(0.5, maxPrice - minPrice);

    const getY = (val: number) => {
      return 56 - ((val - minPrice) / priceRange) * 48 - 4;
    };

    const chartWidth = 145;

    return (
      <div className="relative bg-[#0B0E14] rounded border border-[#1E2638] p-1.5 flex items-center justify-between">
        <svg width={chartWidth} height="60" className="overflow-hidden">
          {/* Confirmed Order Block Zone Box if detected */}
          {ob && (
            <rect
              x="20"
              y={Math.min(getY(ob.high_boundary), getY(ob.low_boundary))}
              width={chartWidth - 25}
              height={Math.max(3, Math.abs(getY(ob.low_boundary) - getY(ob.high_boundary)))}
              fill={isBull ? '#00C076' : '#FF3B53'}
              fillOpacity="0.20"
              stroke={isBull ? '#00C076' : '#FF3B53'}
              strokeWidth="0.8"
              strokeDasharray="2 2"
            />
          )}

          {/* Real Target Line */}
          {data?.targetPrice && (
            <line
              x1="0"
              y1={getY(data.targetPrice)}
              x2={chartWidth}
              y2={getY(data.targetPrice)}
              stroke="#38BDF8"
              strokeWidth="0.8"
              strokeDasharray="3 3"
            />
          )}

          {/* Real Invalidation SL Line */}
          {data?.slPrice && (
            <line
              x1="0"
              y1={getY(data.slPrice)}
              x2={chartWidth}
              y2={getY(data.slPrice)}
              stroke="#FF3B53"
              strokeWidth="0.8"
              strokeDasharray="2 2"
            />
          )}

          {/* Actual 5m Candlestick Bars */}
          {candles.map((c, i) => {
            const candleX = 10 + i * 16;
            const isGreen = c.close >= c.open;
            const topY = getY(Math.max(c.open, c.close));
            const bottomY = getY(Math.min(c.open, c.close));
            const highY = getY(c.high);
            const lowY = getY(c.low);
            const bodyHeight = Math.max(2, Math.abs(bottomY - topY));

            return (
              <g key={i}>
                {/* Wick */}
                <line
                  x1={candleX + 2.5}
                  y1={highY}
                  x2={candleX + 2.5}
                  y2={lowY}
                  stroke={isGreen ? '#00C076' : '#FF3B53'}
                  strokeWidth="0.9"
                />
                {/* Body */}
                <rect
                  x={candleX}
                  y={Math.min(topY, bottomY)}
                  width="5"
                  height={bodyHeight}
                  fill={isGreen ? '#00C076' : '#FF3B53'}
                />
              </g>
            );
          })}
        </svg>

        {/* Real Dynamic Levels Legend */}
        <div className="text-[9px] font-mono space-y-0.5 text-right pl-2 border-l border-[#1E2638]">
          <div className="text-[#38BDF8] flex items-center justify-end gap-1">
            <span>TGT:</span>
            <span className="font-bold">
              {data?.targetPrice ? `₹${data.targetPrice.toFixed(2)}` : 'Structure'}
            </span>
          </div>
          <div className={isBull ? 'text-[#00C076]' : 'text-[#FF3B53]'}>
            <span>Z-OB:</span>
            <span className="font-bold">
              {ob?.zone_entry_z ? `₹${ob.zone_entry_z.toFixed(2)}` : `₹${stock.session_open.toFixed(2)}`}
            </span>
          </div>
          <div className="text-[#FF3B53] flex items-center justify-end gap-1">
            <span>SL:</span>
            <span>
              {data?.slPrice ? `₹${data.slPrice.toFixed(2)}` : `₹${stock.session_low.toFixed(2)}`}
            </span>
          </div>
          <div className="text-[#94A3B8] pt-0.5 border-t border-[#1E2638] font-bold">
            {data?.riskReward ? `R:R 1:${data.riskReward.toFixed(1)}` : 'R:R Dynamic'}
          </div>
        </div>
      </div>
    );
  };

  const renderPickCard = (stock: RankedStock, isBull: boolean, index: number) => {
    const isHovered = hoveredSymbol === stock.symbol;

    return (
      <div
        key={stock.symbol}
        onMouseEnter={() => onHoverSymbol(stock.symbol)}
        onMouseLeave={() => onHoverSymbol(null)}
        className={`bg-[#0B0E14] rounded-lg border p-2.5 transition-all duration-150 flex flex-col gap-2 ${
          isHovered
            ? 'border-[#38BDF8] ring-1 ring-[#38BDF8] shadow-lg scale-[1.01]'
            : isBull
              ? 'border-[#00C076]/40 hover:border-[#00C076]'
              : 'border-[#FF3B53]/40 hover:border-[#FF3B53]'
        }`}
      >
        {/* Header */}
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-1.5 min-w-0">
            <span
              className={`text-[9px] font-bold px-1.5 py-0.5 rounded ${
                isBull ? 'bg-[#00C076] text-black' : 'bg-[#FF3B53] text-white'
              }`}
            >
              PICK #{index + 1}
            </span>
            <span className="font-bold text-white text-xs font-mono">{stock.symbol}</span>
            <span className="text-[9px] text-[#94A3B8] truncate hidden sm:inline">
              {stock.company_name}
            </span>
          </div>

          <div className="flex items-center gap-1.5 font-mono text-right">
            <span className="text-xs font-bold text-white">₹{stock.ltp.toFixed(2)}</span>
            <span
              className={`text-[10px] font-bold px-1 rounded ${
                stock.change_pct >= 0 ? 'bg-[#00C076]/20 text-[#00C076]' : 'bg-[#FF3B53]/20 text-[#FF3B53]'
              }`}
            >
              {stock.change_pct >= 0 ? '+' : ''}
              {stock.change_pct}%
            </span>
          </div>
        </div>

        {/* Quant Badges & Sector */}
        <div className="flex items-center justify-between text-[9px] font-mono">
          <div className="flex items-center gap-1.5">
            <span className="px-1.5 py-0.2 rounded bg-[#182030] text-[#94A3B8] border border-[#1E2638]">
              {stock.sector}
            </span>
            <span
              className={`px-1.5 py-0.2 rounded font-semibold ${
                stock.oi_build_up?.includes('Long')
                  ? 'bg-[#00C076]/15 text-[#00C076] border border-[#00C076]/30'
                  : stock.oi_build_up?.includes('Short')
                    ? 'bg-[#FF3B53]/15 text-[#FF3B53] border border-[#FF3B53]/30'
                    : 'bg-[#182030] text-[#94A3B8]'
              }`}
            >
              {stock.oi_build_up}
            </span>
          </div>
          <div className="text-[#38BDF8] font-bold">
            {stock.strength_score.toFixed(2)}x ADR • {stock.asymmetry_label || `${stock.asymmetry_ratio.toFixed(1)}:1`}
          </div>
        </div>

        {/* Real Candlestick + Order Block Chart */}
        {renderActualCandleChart(stock, isBull)}

        {/* Actions */}
        <div className="flex items-center justify-between pt-1 border-t border-[#1E2638] text-[10px] font-mono">
          <button
            onClick={() => onSelectStock(stock.symbol)}
            className="flex items-center gap-1 text-[#94A3B8] hover:text-[#38BDF8] transition-colors py-0.5"
          >
            <Eye className="w-3.5 h-3.5 text-[#38BDF8]" />
            <span>Inspect OB Zone</span>
          </button>

          {onOpenAdvisor && (
            <button
              onClick={() => onOpenAdvisor(stock.symbol)}
              className="flex items-center gap-1 px-2 py-0.5 rounded bg-[#182030] hover:bg-[#38BDF8] text-[#38BDF8] hover:text-black font-bold transition-all border border-[#38BDF8]/40"
              title="Transfer stock to Personal Trade Advisor"
            >
              <Play className="w-3 h-3" />
              <span>Analyze for My Capital</span>
            </button>
          )}
        </div>
      </div>
    );
  };

  return (
    <div className="bg-[#121721] border border-[#1E2638] rounded-lg p-3 flex flex-col h-full shadow-lg">
      {/* Header */}
      <div className="flex items-center justify-between pb-2 border-b border-[#1E2638] mb-2">
        <div className="flex items-center gap-2">
          <Target className="w-4 h-4 text-[#FBBF24]" />
          <div>
            <h2 className="text-xs font-bold uppercase tracking-wider text-white flex items-center gap-1.5">
              Spotlight Picks
              <span className="text-[10px] px-1.5 py-0.2 rounded bg-[#182030] text-[#FBBF24] font-mono border border-[#1E2638]">
                REAL STRUCTURE
              </span>
            </h2>
            <div className="text-[10px] text-[#94A3B8]">Sector-Diversified • Genuine Institutional Setups</div>
          </div>
        </div>

        {/* Tab Filters */}
        <div className="flex items-center gap-1 bg-[#0B0E14] p-0.5 rounded border border-[#1E2638] text-[10px] font-mono">
          <button
            onClick={() => setActiveTab('ALL')}
            className={`px-2 py-0.5 rounded transition-all ${
              activeTab === 'ALL' ? 'bg-[#182030] text-white font-bold' : 'text-[#94A3B8]'
            }`}
          >
            All ({bullishPicks.length + bearishPicks.length})
          </button>
          <button
            onClick={() => setActiveTab('BULLISH')}
            className={`px-2 py-0.5 rounded transition-all ${
              activeTab === 'BULLISH' ? 'bg-[#00C076]/20 text-[#00C076] font-bold' : 'text-[#94A3B8]'
            }`}
          >
            Bull ({bullishPicks.length})
          </button>
          <button
            onClick={() => setActiveTab('BEARISH')}
            className={`px-2 py-0.5 rounded transition-all ${
              activeTab === 'BEARISH' ? 'bg-[#FF3B53]/20 text-[#FF3B53] font-bold' : 'text-[#94A3B8]'
            }`}
          >
            Bear ({bearishPicks.length})
          </button>
        </div>
      </div>

      {/* Vertically Stacked Picks List (Strictly up to 3 candidates, never forced) */}
      <div className="flex-1 overflow-y-auto space-y-2.5 max-h-[520px] pr-1">
        {/* Bullish Picks Section */}
        {(activeTab === 'ALL' || activeTab === 'BULLISH') && (
          <div className="space-y-2">
            <div className="text-[10px] font-bold uppercase tracking-wide text-[#00C076] flex items-center gap-1">
              <ArrowUpRight className="w-3.5 h-3.5" /> Confirmed Bullish Picks ({bullishPicks.length})
            </div>
            {bullishPicks.length === 0 ? (
              <div className="bg-[#0B0E14] p-2.5 rounded border border-[#1E2638] text-[11px] font-mono text-[#94A3B8] text-center">
                No bullish stocks meet institutional confirmation &amp; sector limits today.
              </div>
            ) : (
              bullishPicks.map((stock, i) => renderPickCard(stock, true, i))
            )}
          </div>
        )}

        {/* Bearish Picks Section */}
        {(activeTab === 'ALL' || activeTab === 'BEARISH') && (
          <div className="space-y-2 pt-2">
            <div className="text-[10px] font-bold uppercase tracking-wide text-[#FF3B53] flex items-center gap-1">
              <ArrowDownRight className="w-3.5 h-3.5" /> Confirmed Bearish Picks ({bearishPicks.length})
            </div>
            {bearishPicks.length === 0 ? (
              <div className="bg-[#0B0E14] p-2.5 rounded border border-[#1E2638] text-[11px] font-mono text-[#94A3B8] text-center">
                No bearish stocks meet institutional confirmation &amp; sector limits today.
              </div>
            ) : (
              bearishPicks.map((stock, i) => renderPickCard(stock, false, i))
            )}
          </div>
        )}
      </div>

      {/* Footer */}
      <div className="mt-2 pt-2 border-t border-[#1E2638] flex items-center justify-between text-[10px] font-mono text-[#94A3B8]">
        <span>Strict: Max 1 / sector</span>
        <span className="text-[#00C076]">Never Forced</span>
      </div>
    </div>
  );
};
