'use client';

import React, { useEffect, useRef } from 'react';
import { createChart, ColorType, IChartApi, ISeriesApi, LineStyle } from 'lightweight-charts';
import { OrderBlockZone, LiquidityLevelSet } from '@/types';

interface OrderBlockChartProps {
  candles: Array<{
    time: number;
    open: number;
    high: number;
    low: number;
    close: number;
    volume: number;
    vwap?: number;
  }>;
  orderBlocks?: OrderBlockZone[];
  liquidityLevels?: LiquidityLevelSet[];
}

export const OrderBlockChart: React.FC<OrderBlockChartProps> = ({
  candles,
  orderBlocks = [],
  liquidityLevels = [],
}) => {
  const chartContainerRef = useRef<HTMLDivElement>(null);
  const chartRef = useRef<IChartApi | null>(null);

  useEffect(() => {
    if (!chartContainerRef.current || candles.length === 0) return;

    // Initialize Lightweight Chart
    const chart = createChart(chartContainerRef.current, {
      layout: {
        background: { type: ColorType.Solid, color: '#0B0E14' },
        textColor: '#94A3B8',
        fontSize: 11,
      },
      grid: {
        vertLines: { color: '#182030' },
        horzLines: { color: '#182030' },
      },
      crosshair: {
        vertLine: { color: '#38BDF8', width: 1, style: LineStyle.Dashed },
        horzLine: { color: '#38BDF8', width: 1, style: LineStyle.Dashed },
      },
      rightPriceScale: {
        borderColor: '#1E2638',
      },
      timeScale: {
        borderColor: '#1E2638',
        timeVisible: true,
        secondsVisible: false,
      },
      width: chartContainerRef.current.clientWidth,
      height: 380,
    });

    chartRef.current = chart;

    // Candlestick Series
    const candleSeries = chart.addCandlestickSeries({
      upColor: '#00C076',
      downColor: '#FF3B53',
      borderVisible: false,
      wickUpColor: '#00C076',
      wickDownColor: '#FF3B53',
    });

    const formattedData = candles.map((c) => ({
      time: c.time as any,
      open: c.open,
      high: c.high,
      low: c.low,
      close: c.close,
    }));
    candleSeries.setData(formattedData);

    // Volume Series
    const volumeSeries = chart.addHistogramSeries({
      color: '#1E2638',
      priceFormat: {
        type: 'volume',
      },
      priceScaleId: '', // overlay
    });
    volumeSeries.priceScale().applyOptions({
      scaleMargins: {
        top: 0.8,
        bottom: 0,
      },
    });

    const volData = candles.map((c) => ({
      time: c.time as any,
      value: c.volume,
      color: c.close >= c.open ? 'rgba(0, 192, 118, 0.25)' : 'rgba(255, 59, 83, 0.25)',
    }));
    volumeSeries.setData(volData);

    // Overlay Z, S1, R2 lines if available
    if (liquidityLevels.length > 0) {
      const lvl = liquidityLevels[0];

      // Z level (Entry)
      candleSeries.createPriceLine({
        price: lvl.z_level,
        color: '#38BDF8',
        lineWidth: 2,
        lineStyle: LineStyle.Solid,
        axisLabelVisible: true,
        title: `Z (Entry): ₹${lvl.z_level}`,
      });

      // S1 (Stop Loss / Invalidation)
      candleSeries.createPriceLine({
        price: lvl.s1,
        color: '#FF3B53',
        lineWidth: 2,
        lineStyle: LineStyle.Dashed,
        axisLabelVisible: true,
        title: `S1 (SL): ₹${lvl.s1}`,
      });

      // R2 (Primary Target)
      candleSeries.createPriceLine({
        price: lvl.r2,
        color: '#00C076',
        lineWidth: 2,
        lineStyle: LineStyle.Dashed,
        axisLabelVisible: true,
        title: `R2 (Target): ₹${lvl.r2}`,
      });
    }

    chart.timeScale().fitContent();

    const handleResize = () => {
      if (chartContainerRef.current) {
        chart.applyOptions({ width: chartContainerRef.current.clientWidth });
      }
    };
    window.addEventListener('resize', handleResize);

    return () => {
      window.removeEventListener('resize', handleResize);
      chart.remove();
    };
  }, [candles, liquidityLevels]);

  return (
    <div className="relative w-full rounded border border-[#1E2638] overflow-hidden">
      <div ref={chartContainerRef} className="w-full h-[380px]" />
    </div>
  );
};
