'use client';

import React, { useRef, useState, useMemo, useEffect } from 'react';
import { RankedStock, StockTrajectory } from '@/types';
import { Activity, Clock, Eye, Crosshair } from 'lucide-react';
import { api } from '@/lib/api';
import * as d3 from 'd3';

interface MarketTrajectoryCanvasProps {
  allRanked: RankedStock[];
  hoveredSymbol: string | null;
  onHoverSymbol: (symbol: string | null) => void;
  onSelectStock: (symbol: string) => void;
}

export const MarketTrajectoryCanvas: React.FC<MarketTrajectoryCanvasProps> = ({
  allRanked,
  hoveredSymbol,
  onHoverSymbol,
  onSelectStock,
}) => {
  const containerRef = useRef<HTMLDivElement>(null);
  const [filterMode, setFilterMode] = useState<'CONTENDERS' | 'PICKS' | 'ALL'>('CONTENDERS');
  const [trajectories, setTrajectories] = useState<StockTrajectory[]>([]);
  const [crosshairX, setCrosshairX] = useState<number | null>(null);

  // Fetch real recorded intraday paths
  const fetchTrajectories = () => {
    api.getTrajectories()
      .then((data) => {
        if (data && data.trajectories) {
          setTrajectories(data.trajectories);
        }
      })
      .catch((err) => console.debug('Failed to fetch real trajectories:', err));
  };

  useEffect(() => {
    fetchTrajectories();
    const interval = setInterval(fetchTrajectories, 15000);
    return () => clearInterval(interval);
  }, []);

  // Filter stocks according to mode
  const rankedMap = useMemo(() => {
    const map = new Map<string, RankedStock>();
    allRanked.forEach((s) => map.set(s.symbol, s));
    return map;
  }, [allRanked]);

  const displayTrajectories = useMemo(() => {
    return trajectories.filter((traj) => {
      const ranked = rankedMap.get(traj.symbol);
      if (!ranked) return false;
      if (filterMode === 'PICKS') return ranked.is_selected_pick;
      if (filterMode === 'CONTENDERS') return ranked.is_top_contender || ranked.is_selected_pick;
      return true;
    });
  }, [trajectories, rankedMap, filterMode]);

  // Dimensions
  const width = 560;
  const height = 480;
  const padding = { top: 35, right: 85, bottom: 35, left: 45 };
  const chartWidth = width - padding.left - padding.right;
  const chartHeight = height - padding.top - padding.bottom;
  const centerY = padding.top + chartHeight / 2;

  // Time Scale (X-Axis): from earliest timestamp to latest timestamp in dataset
  const { minTime, maxTime } = useMemo(() => {
    let minT = Infinity;
    let maxT = -Infinity;
    displayTrajectories.forEach((traj) => {
      traj.points.forEach((p) => {
        if (p.timestamp < minT) minT = p.timestamp;
        if (p.timestamp > maxT) maxT = p.timestamp;
      });
    });
    if (minT === Infinity || maxT === -Infinity || minT === maxT) {
      const now = Math.floor(Date.now() / 1000);
      return { minTime: now - 3600 * 5, maxTime: now };
    }
    return { minTime: minT, maxTime: maxT };
  }, [displayTrajectories]);

  const xScale = useMemo(() => {
    return d3.scaleLinear()
      .domain([minTime, maxTime])
      .range([padding.left, width - padding.right]);
  }, [minTime, maxTime, padding.left, width, padding.right]);

  // Vertical ADR Strength Scale (Y-Axis)
  const maxStrength = 3.5;
  const yScale = useMemo(() => {
    return d3.scaleLinear()
      .domain([-maxStrength, maxStrength])
      .range([height - padding.bottom, padding.top]);
  }, [maxStrength, height, padding.bottom, padding.top]);

  // Construct real multi-point polyline path data for each stock
  const stockPaths = useMemo(() => {
    return displayTrajectories.map((traj) => {
      const ranked = rankedMap.get(traj.symbol);
      const isBull = ranked?.dominant_direction === 'BULLISH';
      const isBear = ranked?.dominant_direction === 'BEARISH';

      // Generate authentic multi-segment path through recorded timestamps
      const sortedPoints = [...traj.points].sort((a, b) => a.timestamp - b.timestamp);
      
      let pathData = '';
      if (sortedPoints.length === 1) {
        const x = xScale(sortedPoints[0].timestamp);
        const y = yScale(Math.max(-maxStrength, Math.min(maxStrength, sortedPoints[0].normalized_val)));
        pathData = `M ${padding.left} ${centerY} L ${x} ${y}`;
      } else {
        pathData = sortedPoints.map((p, idx) => {
          const x = xScale(p.timestamp);
          const clampedVal = Math.max(-maxStrength, Math.min(maxStrength, p.normalized_val));
          const y = yScale(clampedVal);
          return `${idx === 0 ? 'M' : 'L'} ${x.toFixed(1)} ${y.toFixed(1)}`;
        }).join(' ');
      }

      const lastPoint = sortedPoints[sortedPoints.length - 1];
      const endX = lastPoint ? xScale(lastPoint.timestamp) : width - padding.right;
      const endY = lastPoint ? yScale(Math.max(-maxStrength, Math.min(maxStrength, lastPoint.normalized_val))) : centerY;

      return {
        traj,
        ranked,
        pathData,
        endX,
        endY,
        isBull,
        isBear,
        lastVal: lastPoint ? lastPoint.normalized_val : 0.0
      };
    });
  }, [displayTrajectories, rankedMap, xScale, yScale, padding.left, width, padding.right, centerY, maxStrength]);

  const activeStock = useMemo(() => {
    if (!hoveredSymbol) return null;
    return stockPaths.find((p) => p.traj.symbol === hoveredSymbol) || null;
  }, [hoveredSymbol, stockPaths]);

  // Crosshair time format
  const crosshairTimeStr = useMemo(() => {
    if (crosshairX === null) return null;
    const ts = xScale.invert(crosshairX);
    const d = new Date(ts * 1000);
    return d.toLocaleTimeString('en-IN', { timeZone: 'Asia/Kolkata', hour: '2-digit', minute: '2-digit', hour12: false });
  }, [crosshairX, xScale]);

  return (
    <div className="bg-[#121721] border border-[#1E2638] rounded-lg p-3 flex flex-col h-full shadow-lg relative select-none">
      {/* Header & Controls */}
      <div className="flex items-center justify-between pb-2 border-b border-[#1E2638] mb-2">
        <div className="flex items-center gap-2">
          <Activity className="w-4 h-4 text-[#38BDF8]" />
          <div>
            <h2 className="text-xs font-bold uppercase tracking-wider text-white flex items-center gap-1.5">
              Market Trajectories
              <span className="text-[10px] px-1.5 py-0.2 rounded bg-[#182030] text-[#38BDF8] font-mono border border-[#1E2638]">
                REAL INTRADAY
              </span>
            </h2>
            <div className="text-[10px] text-[#94A3B8]">Recorded 5m Excursion Normalized by 35-Session ADR</div>
          </div>
        </div>

        {/* Filter Pills */}
        <div className="flex items-center gap-1 bg-[#0B0E14] p-0.5 rounded border border-[#1E2638] text-[10px] font-mono">
          <button
            onClick={() => setFilterMode('CONTENDERS')}
            className={`px-2 py-0.5 rounded transition-all ${
              filterMode === 'CONTENDERS' ? 'bg-[#182030] text-white font-bold border border-[#38BDF8]/40' : 'text-[#94A3B8] hover:text-white'
            }`}
          >
            Contenders ({displayTrajectories.length})
          </button>
          <button
            onClick={() => setFilterMode('PICKS')}
            className={`px-2 py-0.5 rounded transition-all ${
              filterMode === 'PICKS' ? 'bg-[#182030] text-[#00C076] font-bold border border-[#00C076]/40' : 'text-[#94A3B8] hover:text-white'
            }`}
          >
            Picks
          </button>
          <button
            onClick={() => setFilterMode('ALL')}
            className={`px-2 py-0.5 rounded transition-all ${
              filterMode === 'ALL' ? 'bg-[#182030] text-white font-bold border border-[#38BDF8]/40' : 'text-[#94A3B8] hover:text-white'
            }`}
          >
            All F&amp;O
          </button>
        </div>
      </div>

      {/* SVG Canvas Area */}
      <div
        ref={containerRef}
        onMouseMove={(e) => {
          if (!containerRef.current) return;
          const rect = containerRef.current.getBoundingClientRect();
          const svgX = ((e.clientX - rect.left) / rect.width) * width;
          if (svgX >= padding.left && svgX <= width - padding.right) {
            setCrosshairX(svgX);
          } else {
            setCrosshairX(null);
          }
        }}
        onMouseLeave={() => setCrosshairX(null)}
        className="flex-1 w-full min-h-[380px] relative overflow-hidden bg-[#0B0E14] rounded border border-[#1E2638]/50"
      >
        <svg
          viewBox={`0 0 ${width} ${height}`}
          className="w-full h-full"
          preserveAspectRatio="xMidYMid meet"
        >
          {/* Grid lines & Levels */}
          {[1.0, 2.0, 3.0].map((lvl) => (
            <g key={`lvl-${lvl}`}>
              {/* Bullish reference level */}
              <line
                x1={padding.left}
                y1={yScale(lvl)}
                x2={width - padding.right}
                y2={yScale(lvl)}
                stroke="#00C076"
                strokeWidth={0.7}
                strokeDasharray="3 4"
                strokeOpacity={0.25}
              />
              <text
                x={padding.left - 6}
                y={yScale(lvl) + 3}
                fill="#00C076"
                opacity={0.6}
                fontSize={9}
                fontFamily="monospace"
                textAnchor="end"
              >
                +{lvl}x
              </text>

              {/* Bearish reference level */}
              <line
                x1={padding.left}
                y1={yScale(-lvl)}
                x2={width - padding.right}
                y2={yScale(-lvl)}
                stroke="#FF3B53"
                strokeWidth={0.7}
                strokeDasharray="3 4"
                strokeOpacity={0.25}
              />
              <text
                x={padding.left - 6}
                y={yScale(-lvl) + 3}
                fill="#FF3B53"
                opacity={0.6}
                fontSize={9}
                fontFamily="monospace"
                textAnchor="end"
              >
                -{lvl}x
              </text>
            </g>
          ))}

          {/* Central Neutral Baseline (Session Open = 0.0) */}
          <line
            x1={padding.left}
            y1={centerY}
            x2={width - padding.right}
            y2={centerY}
            stroke="#94A3B8"
            strokeWidth={1.2}
            strokeDasharray="4 4"
            strokeOpacity={0.4}
          />
          <text
            x={padding.left - 6}
            y={centerY + 3}
            fill="#94A3B8"
            fontSize={10}
            fontFamily="monospace"
            textAnchor="end"
            fontWeight="bold"
          >
            0.0
          </text>
          <text
            x={padding.left + 8}
            y={centerY - 5}
            fill="#94A3B8"
            fontSize={9}
            fontFamily="monospace"
            opacity={0.6}
          >
            SESSION OPEN BASELINE
          </text>

          {/* Time axis markers */}
          {[minTime, minTime + (maxTime - minTime) * 0.33, minTime + (maxTime - minTime) * 0.66, maxTime].map((t, idx) => {
            const x = xScale(t);
            const dateStr = new Date(t * 1000).toLocaleTimeString('en-IN', {
              timeZone: 'Asia/Kolkata',
              hour: '2-digit',
              minute: '2-digit',
              hour12: false
            });
            return (
              <text
                key={idx}
                x={x}
                y={height - 12}
                fill="#94A3B8"
                fontSize={9}
                fontFamily="monospace"
                textAnchor="middle"
                opacity={0.6}
              >
                {dateStr}
              </text>
            );
          })}

          {/* Real Stock Trajectory Polylines */}
          {stockPaths.map(({ traj, ranked, pathData, endX, endY, isBull, isBear }) => {
            const isHovered = hoveredSymbol === traj.symbol;
            const isDimmed = hoveredSymbol && !isHovered;
            const isPick = ranked?.is_selected_pick;

            const strokeColor = isHovered
              ? '#38BDF8'
              : isBull
                ? '#00C076'
                : isBear
                  ? '#FF3B53'
                  : '#FBBF24';

            const strokeWidth = isHovered ? 3.0 : isPick ? 2.0 : 1.2;
            const strokeOpacity = isHovered ? 1.0 : isDimmed ? 0.15 : isPick ? 0.9 : 0.5;

            return (
              <g
                key={traj.symbol}
                className="cursor-pointer transition-all duration-150"
                onMouseEnter={() => onHoverSymbol(traj.symbol)}
                onMouseLeave={() => onHoverSymbol(null)}
                onClick={() => onSelectStock(traj.symbol)}
              >
                {/* Invisible wide targeting stroke */}
                <path
                  d={pathData}
                  fill="none"
                  stroke="transparent"
                  strokeWidth={14}
                />

                {/* Actual Recorded Price Polyline */}
                <path
                  d={pathData}
                  fill="none"
                  stroke={strokeColor}
                  strokeWidth={strokeWidth}
                  strokeOpacity={strokeOpacity}
                />

                {/* End Point Marker */}
                <circle
                  cx={endX}
                  cy={endY}
                  r={isHovered ? 4.5 : isPick ? 3.5 : 2}
                  fill={strokeColor}
                  fillOpacity={isHovered ? 1.0 : isDimmed ? 0.3 : 0.9}
                  stroke="#0B0E14"
                  strokeWidth={1}
                />

                {/* Ticker Label */}
                {(isHovered || isPick || (ranked?.rank_in_direction && ranked.rank_in_direction <= 3)) && (
                  <text
                    x={endX + 6}
                    y={endY + 3}
                    fill={isHovered ? '#38BDF8' : strokeColor}
                    fontSize={isHovered ? 11 : 9}
                    fontWeight={isHovered || isPick ? 'bold' : 'normal'}
                    fontFamily="monospace"
                    opacity={isDimmed ? 0.2 : 1.0}
                  >
                    {traj.symbol}
                    {isPick && ' ★'}
                  </text>
                )}
              </g>
            );
          })}

          {/* Interactive Crosshair */}
          {crosshairX !== null && (
            <g>
              <line
                x1={crosshairX}
                y1={padding.top}
                x2={crosshairX}
                y2={height - padding.bottom}
                stroke="#38BDF8"
                strokeWidth={1}
                strokeDasharray="2 3"
                opacity={0.8}
              />
              <rect
                x={crosshairX - 25}
                y={padding.top - 20}
                width={50}
                height={16}
                fill="#182030"
                stroke="#38BDF8"
                strokeWidth={0.8}
                rx={2}
              />
              <text
                x={crosshairX}
                y={padding.top - 8}
                fill="#38BDF8"
                fontSize={9}
                fontFamily="monospace"
                textAnchor="middle"
                fontWeight="bold"
              >
                {crosshairTimeStr}
              </text>
            </g>
          )}
        </svg>

        {/* Floating Active Stock HUD Tooltip */}
        {activeStock && activeStock.ranked && (
          <div className="absolute top-2 left-2 bg-[#182030]/95 backdrop-blur-md border border-[#38BDF8]/60 rounded-md p-2.5 shadow-xl text-xs font-mono pointer-events-none z-20 min-w-[220px]">
            <div className="flex items-center justify-between border-b border-[#1E2638] pb-1 mb-1.5">
              <span className="font-bold text-white text-sm flex items-center gap-1">
                {activeStock.ranked.symbol}
                {activeStock.ranked.is_selected_pick && (
                  <span className="text-[9px] px-1 py-0.2 rounded bg-[#00C076] text-black font-bold">
                    PICK
                  </span>
                )}
              </span>
              <span
                className={`font-bold ${
                  activeStock.ranked.change_pct >= 0 ? 'text-[#00C076]' : 'text-[#FF3B53]'
                }`}
              >
                {activeStock.ranked.change_pct >= 0 ? '+' : ''}
                {activeStock.ranked.change_pct}%
              </span>
            </div>
            <div className="text-[10px] text-[#94A3B8] truncate mb-1">
              {activeStock.ranked.company_name} • {activeStock.ranked.sector}
            </div>
            <div className="grid grid-cols-2 gap-1 text-[11px] text-[#E2E8F0] pt-1">
              <div>
                <span className="text-[#94A3B8] text-[9px] block">LTP</span>
                ₹{activeStock.ranked.ltp.toFixed(2)}
              </div>
              <div>
                <span className="text-[#94A3B8] text-[9px] block">STRENGTH</span>
                <span className="text-[#38BDF8] font-bold">
                  {activeStock.ranked.strength_score.toFixed(2)}x ADR
                </span>
              </div>
              <div>
                <span className="text-[#94A3B8] text-[9px] block">ASYMMETRY</span>
                <span className="text-white font-medium">
                  {activeStock.ranked.asymmetry_label || `${activeStock.ranked.asymmetry_ratio.toFixed(1)}:1`}
                </span>
              </div>
              <div>
                <span className="text-[#94A3B8] text-[9px] block">FUTURES OI</span>
                <span
                  className={
                    activeStock.ranked.oi_build_up?.includes('Long')
                      ? 'text-[#00C076]'
                      : activeStock.ranked.oi_build_up?.includes('Short')
                        ? 'text-[#FF3B53]'
                        : 'text-[#94A3B8]'
                  }
                >
                  {activeStock.ranked.oi_build_up}
                </span>
              </div>
            </div>
            <div className="mt-2 text-[9px] text-[#38BDF8] flex items-center gap-1 justify-end">
              <Eye className="w-3 h-3" /> Click to Inspect Order Block
            </div>
          </div>
        )}
      </div>

      {/* Footer Metrics Strip */}
      <div className="mt-2 pt-2 border-t border-[#1E2638] flex items-center justify-between text-[10px] font-mono text-[#94A3B8]">
        <div className="flex items-center gap-3">
          <span className="flex items-center gap-1 text-[#00C076]">
            <span className="w-2 h-2 rounded-full bg-[#00C076]" /> Bullish Polyline (+ADR)
          </span>
          <span className="flex items-center gap-1 text-[#FF3B53]">
            <span className="w-2 h-2 rounded-full bg-[#FF3B53]" /> Bearish Polyline (-ADR)
          </span>
        </div>
        <span className="text-[#38BDF8]">Authentic 5m Recorded Trajectories</span>
      </div>
    </div>
  );
};
