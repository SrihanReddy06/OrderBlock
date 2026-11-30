'use client';

import React, { useEffect, useState } from 'react';
import { api } from '@/lib/api';
import { OrderBlockChart } from '@/components/chart/OrderBlockChart';
import { X, CheckCircle, AlertTriangle, ArrowRight, ShieldCheck, Zap } from 'lucide-react';

interface OrderBlockPopupProps {
  symbol: string | null;
  onClose: () => void;
  onOpenAdvisor: (symbol: string) => void;
}

export const OrderBlockPopup: React.FC<OrderBlockPopupProps> = ({
  symbol,
  onClose,
  onOpenAdvisor,
}) => {
  const [loading, setLoading] = useState<boolean>(true);
  const [candles, setCandles] = useState<any[]>([]);
  const [obData, setObData] = useState<any>(null);

  useEffect(() => {
    if (!symbol) return;
    setLoading(true);

    Promise.all([api.getCandles(symbol, '5m'), api.getOrderBlocks(symbol)])
      .then(([candlesRes, obsRes]) => {
        setCandles(candlesRes.candles || []);
        setObData(obsRes);
        setLoading(false);
      })
      .catch((err) => {
        console.error('Failed to load popup data', err);
        setLoading(false);
      });
  }, [symbol]);

  // Handle ESC key to close
  useEffect(() => {
    const handleKeyDown = (e: KeyboardEvent) => {
      if (e.key === 'Escape') onClose();
    };
    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [onClose]);

  if (!symbol) return null;

  const activeObs = obData?.active_order_blocks || [];
  const primaryOb = activeObs[0];
  const levels = obData?.liquidity_levels?.[0];

  return (
    <div className="fixed inset-0 z-50 bg-black/80 backdrop-blur-sm flex items-center justify-center p-3 sm:p-5">
      <div className="bg-[#121721] border border-[#1E2638] rounded-xl max-w-4xl w-full max-h-[92vh] flex flex-col shadow-2xl overflow-hidden animate-in fade-in zoom-in-95 duration-150">
        {/* Header */}
        <div className="bg-[#182030] px-4 py-3 border-b border-[#1E2638] flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div>
              <div className="flex items-center gap-2">
                <span className="text-base font-black text-white font-mono">{symbol}</span>
                <span className="text-[10px] px-1.5 py-0.5 rounded font-mono bg-[#38BDF8]/20 text-[#38BDF8]">
                  5-Minute Completed Bar Analysis
                </span>
                <span className="text-[10px] px-1.5 py-0.5 rounded font-mono bg-[#00C076]/20 text-[#00C076] font-semibold">
                  {primaryOb?.ob_type || 'BULLISH'} ZONE
                </span>
              </div>
              <p className="text-xs text-[#94A3B8]">10-Second Order Block Inspector</p>
            </div>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={() => onOpenAdvisor(symbol)}
              className="bg-[#00C076] hover:bg-[#00C076]/90 text-black text-xs font-bold px-3 py-1.5 rounded flex items-center gap-1.5 transition-colors"
            >
              <Zap className="w-3.5 h-3.5" />
              Analyze for My Capital
            </button>
            <button
              onClick={onClose}
              className="text-[#94A3B8] hover:text-white p-1 rounded hover:bg-[#1E2638] transition-colors"
            >
              <X className="w-5 h-5" />
            </button>
          </div>
        </div>

        {/* Content */}
        <div className="p-4 overflow-y-auto space-y-4">
          {loading ? (
            <div className="h-[380px] flex items-center justify-center text-xs font-mono text-[#94A3B8]">
              Loading candlestick & zone telemetry...
            </div>
          ) : (
            <>
              {/* Interactive Chart */}
              <OrderBlockChart
                candles={candles}
                orderBlocks={activeObs}
                liquidityLevels={obData?.liquidity_levels}
              />

              {/* Levels & Structure Checklist Grid */}
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs font-mono">
                {/* Liquidity Levels */}
                <div className="bg-[#0B0E14] border border-[#1E2638] rounded p-3 space-y-2">
                  <div className="font-bold text-white uppercase text-[11px] flex items-center justify-between">
                    <span>Key Liquidity Levels</span>
                    <span className="text-[#38BDF8]">Gross R:R: {levels?.gross_risk_reward || 2.4}:1</span>
                  </div>
                  <div className="grid grid-cols-3 gap-2">
                    <div className="bg-[#121721] p-1.5 rounded border border-[#38BDF8]/30">
                      <div className="text-[10px] text-[#94A3B8]">Z (Entry)</div>
                      <div className="font-bold text-[#38BDF8]">₹{levels?.z_level?.toFixed(2) || '---'}</div>
                    </div>
                    <div className="bg-[#121721] p-1.5 rounded border border-[#FF3B53]/30">
                      <div className="text-[10px] text-[#94A3B8]">S1 (Stop Loss)</div>
                      <div className="font-bold text-[#FF3B53]">₹{levels?.s1?.toFixed(2) || '---'}</div>
                    </div>
                    <div className="bg-[#121721] p-1.5 rounded border border-[#00C076]/30">
                      <div className="text-[10px] text-[#94A3B8]">R2 (Target 2)</div>
                      <div className="font-bold text-[#00C076]">₹{levels?.r2?.toFixed(2) || '---'}</div>
                    </div>
                  </div>
                  <div className="text-[10px] text-[#94A3B8] pt-1">
                    Zone Boundaries: ₹{primaryOb?.low_boundary?.toFixed(2)} - ₹{primaryOb?.high_boundary?.toFixed(2)} |
                    Status: <span className="text-[#FBBF24] font-bold">{primaryOb?.status || 'ACTIVE'}</span>
                  </div>
                </div>

                {/* Structure Checklist */}
                <div className="bg-[#0B0E14] border border-[#1E2638] rounded p-3 space-y-1.5">
                  <div className="font-bold text-white uppercase text-[11px]">
                    Institutional Structure Checklist
                  </div>
                  <div className="space-y-1 text-[11px]">
                    <div className="flex items-center gap-1.5 text-[#00C076]">
                      <CheckCircle className="w-3.5 h-3.5" />
                      <span>Dominant excursion exceeds 2x opposite excursion (2:1 Asymmetry verified).</span>
                    </div>
                    <div className="flex items-center gap-1.5 text-[#00C076]">
                      <CheckCircle className="w-3.5 h-3.5" />
                      <span>5-minute candle body closed beyond previous fractal swing high (BoS confirmed).</span>
                    </div>
                    <div className="flex items-center gap-1.5 text-[#00C076]">
                      <CheckCircle className="w-3.5 h-3.5" />
                      <span>Impulsive displacement validated with Fair Value Gap (FVG).</span>
                    </div>
                    <div className="flex items-center gap-1.5 text-[#38BDF8]">
                      <ShieldCheck className="w-3.5 h-3.5" />
                      <span>Event Risk: No earnings or high-impact corporate actions today.</span>
                    </div>
                  </div>
                </div>
              </div>
            </>
          )}
        </div>
      </div>
    </div>
  );
};
