'use client';

import React, { useEffect, useState } from 'react';
import { api } from '@/lib/api';
import { MarketRankingSnapshot, ConditionalTradePlan } from '@/types';
import { Header } from '@/components/layout/Header';
import { MarketTrajectoryCanvas } from '@/components/terminal/MarketTrajectoryCanvas';
import { AnalyticalTiles } from '@/components/terminal/AnalyticalTiles';
import { SpotlightPicksColumn } from '@/components/terminal/SpotlightPicksColumn';
import { PicksSpotlight } from '@/components/terminal/PicksSpotlight';
import { TopBoards } from '@/components/terminal/TopBoards';
import { OrderBlockPopup } from '@/components/popup/OrderBlockPopup';
import { AdvisorPanel } from '@/components/advisor/AdvisorPanel';
import { MarketXRayView } from '@/components/xray/MarketXRayView';
import { LiveMonitorView } from '@/components/monitor/LiveMonitorView';
import { JournalView } from '@/components/journal/JournalView';
import { BacktestView } from '@/components/backtest/BacktestView';
import { DiagnosticsView } from '@/components/diagnostics/DiagnosticsView';
import { LayoutGrid, TableProperties } from 'lucide-react';

export default function Home() {
  const [activeTab, setActiveTab] = useState<string>('today');
  const [userMode, setUserMode] = useState<'beginner' | 'advanced'>('beginner');
  const [terminalViewMode, setTerminalViewMode] = useState<'3-column' | 'table'>('3-column');
  const [hoveredSymbol, setHoveredSymbol] = useState<string | null>(null);
  const [theme, setTheme] = useState<'dark' | 'light'>('dark');
  const [rankings, setRankings] = useState<MarketRankingSnapshot | null>(null);
  const [selectedStock, setSelectedStock] = useState<string | null>(null);

  const fetchRankings = () => {
    api.getRankings()
      .then((data) => setRankings(data))
      .catch((err) => console.error('Failed to fetch rankings', err));
  };

  useEffect(() => {
    fetchRankings();
    const interval = setInterval(fetchRankings, 10000); // Poll every 10s
    return () => clearInterval(interval);
  }, []);

  const toggleTheme = () => {
    setTheme(theme === 'dark' ? 'light' : 'dark');
    if (typeof document !== 'undefined') {
      document.documentElement.classList.toggle('light');
    }
  };

  const handleStartMonitorTrade = async (plan: ConditionalTradePlan) => {
    if (!plan.recommended_entry_price || !plan.target_selling_price || !plan.stop_loss_price) return;
    await api.startTrade({
      plan_id: plan.plan_id,
      symbol: plan.symbol,
      entry_price: plan.recommended_entry_price,
      target_price: plan.target_selling_price,
      stop_loss_price: plan.stop_loss_price,
      quantity: plan.allocated_quantity || 1,
      capital: plan.investment_required || plan.user_capital,
      strategy_id: plan.strategy_id || 'OB_RETEST',
      sector: plan.sector || 'GENERAL'
    });
    setActiveTab('monitor');
  };

  const handleExecutePaperTrade = async (plan: ConditionalTradePlan) => {
    if (!plan.recommended_entry_price || !plan.target_selling_price || !plan.stop_loss_price) return;
    await api.executePaperOrder({
      account_id: 'SIM_1000',
      symbol: plan.symbol,
      direction: plan.direction,
      quantity: plan.allocated_quantity || 1,
      entry_price: plan.recommended_entry_price,
      target_price: plan.target_selling_price,
      stop_loss_price: plan.stop_loss_price,
    });
    setActiveTab('strategylab');
  };

  return (
    <div className="min-h-screen bg-[#0B0E14] text-[#E2E8F0] flex flex-col font-sans">
      <Header
        activeTab={activeTab}
        setActiveTab={setActiveTab}
        userMode={userMode}
        setUserMode={setUserMode}
        bullishCount={rankings?.bullish_count || 0}
        bearishCount={rankings?.bearish_count || 0}
        choppyCount={rankings?.choppy_count || 0}
        theme={theme}
        toggleTheme={toggleTheme}
      />

      <main className="flex-1 w-full max-w-[1720px] mx-auto p-2 sm:p-3 space-y-3">
        {/* Today (Primary Landing Page — Personal Trade Advisor) */}
        {activeTab === 'today' && (
          <AdvisorPanel
            userMode={userMode}
            onStartMonitorTrade={handleStartMonitorTrade}
            onExecutePaperTrade={handleExecutePaperTrade}
            initialSymbol={selectedStock}
          />
        )}

        {/* Market Intelligence (Market X-Ray & Sector Flow) */}
        {activeTab === 'market' && (
          <MarketXRayView
            onSelectStockForAdvisor={(sym) => {
              setSelectedStock(sym);
              setActiveTab('today');
            }}
          />
        )}

        {/* Opportunities (Advanced 3-Column OrderBlock Terminal) */}
        {activeTab === 'opportunities' && (
          <div className="flex flex-col gap-3">
            {/* View Mode Bar */}
            <div className="flex items-center justify-between bg-[#121721] border border-[#1E2638] px-3 py-1.5 rounded-lg text-xs font-mono">
              <div className="flex items-center gap-2">
                <span className="text-[#94A3B8]">OPPORTUNITIES LAYOUT:</span>
                <div className="flex items-center gap-1 bg-[#0B0E14] p-0.5 rounded border border-[#1E2638]">
                  <button
                    onClick={() => setTerminalViewMode('3-column')}
                    className={`flex items-center gap-1.5 px-2.5 py-1 rounded transition-all ${
                      terminalViewMode === '3-column'
                        ? 'bg-[#182030] text-[#38BDF8] font-bold border border-[#38BDF8]/40 shadow-sm'
                        : 'text-[#94A3B8] hover:text-white'
                    }`}
                  >
                    <LayoutGrid className="w-3.5 h-3.5" />
                    <span>3-Column Visualizer (40 / 30 / 30)</span>
                  </button>
                  <button
                    onClick={() => setTerminalViewMode('table')}
                    className={`flex items-center gap-1.5 px-2.5 py-1 rounded transition-all ${
                      terminalViewMode === 'table'
                        ? 'bg-[#182030] text-[#38BDF8] font-bold border border-[#38BDF8]/40 shadow-sm'
                        : 'text-[#94A3B8] hover:text-white'
                    }`}
                  >
                    <TableProperties className="w-3.5 h-3.5" />
                    <span>Table Inspection Mode</span>
                  </button>
                </div>
              </div>

              <div className="hidden md:flex items-center gap-2 text-[11px] text-[#94A3B8]">
                <span>Universe: <strong className="text-white">NSE F&amp;O ({rankings?.total_universe_count || 218})</strong></span>
                <span>•</span>
                <span>Sync: <strong className="text-[#00C076]">Active 60s</strong></span>
                <span>•</span>
                <span>Framerate: <strong className="text-[#38BDF8]">60 FPS</strong></span>
              </div>
            </div>

            {/* 3-Column Visualizer Mode */}
            {terminalViewMode === '3-column' && (
              <div className="grid grid-cols-1 lg:grid-cols-12 gap-3 min-h-[580px]">
                {/* Left Section: 40% (lg:col-span-5) */}
                <div className="lg:col-span-5 flex flex-col">
                  <MarketTrajectoryCanvas
                    allRanked={rankings?.all_ranked || []}
                    hoveredSymbol={hoveredSymbol}
                    onHoverSymbol={setHoveredSymbol}
                    onSelectStock={(sym) => setSelectedStock(sym)}
                  />
                </div>

                {/* Middle Section: 30% (lg:col-span-4) */}
                <div className="lg:col-span-4 flex flex-col">
                  <AnalyticalTiles
                    bullishTop20={rankings?.bullish_top_20 || []}
                    bearishTop20={rankings?.bearish_top_20 || []}
                    hoveredSymbol={hoveredSymbol}
                    onHoverSymbol={setHoveredSymbol}
                    onSelectStock={(sym) => setSelectedStock(sym)}
                  />
                </div>

                {/* Right Section: 30% (lg:col-span-3) */}
                <div className="lg:col-span-3 flex flex-col">
                  <SpotlightPicksColumn
                    bullishPicks={rankings?.bullish_picks || []}
                    bearishPicks={rankings?.bearish_picks || []}
                    hoveredSymbol={hoveredSymbol}
                    onHoverSymbol={setHoveredSymbol}
                    onSelectStock={(sym) => setSelectedStock(sym)}
                    onOpenAdvisor={(sym) => {
                      setSelectedStock(sym);
                      setActiveTab('today');
                    }}
                  />
                </div>
              </div>
            )}

            {/* Table Inspection Mode */}
            {terminalViewMode === 'table' && (
              <div className="space-y-4">
                <PicksSpotlight
                  bullishPicks={rankings?.bullish_picks || []}
                  bearishPicks={rankings?.bearish_picks || []}
                  onSelectStock={(sym) => setSelectedStock(sym)}
                />
                <TopBoards
                  bullishTop20={rankings?.bullish_top_20 || []}
                  bearishTop20={rankings?.bearish_top_20 || []}
                  onSelectStock={(sym) => setSelectedStock(sym)}
                />
              </div>
            )}
          </div>
        )}

        {/* Live Trade Guidance Monitor */}
        {activeTab === 'monitor' && <LiveMonitorView />}

        {/* Intelligent Trading Journal */}
        {activeTab === 'journal' && <JournalView />}

        {/* Strategy Lab & Historical Backtest */}
        {activeTab === 'strategylab' && <BacktestView />}

        {/* Diagnostics & Feed Configuration */}
        {activeTab === 'diagnostics' && <DiagnosticsView />}
      </main>

      {/* 10-Second Order Block Popup */}
      <OrderBlockPopup
        symbol={selectedStock}
        onClose={() => setSelectedStock(null)}
        onOpenAdvisor={(sym) => {
          setSelectedStock(null);
          setActiveTab('today');
        }}
      />
    </div>
  );
}
