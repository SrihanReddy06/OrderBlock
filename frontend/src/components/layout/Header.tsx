'use client';

import React, { useEffect, useState } from 'react';
import { Activity, ShieldAlert, Clock, Moon, Sun, TrendingUp, TrendingDown, Wifi, WifiOff, RefreshCw, Radio, Settings as SettingsIcon, X, Check } from 'lucide-react';
import { api } from '@/lib/api';
import { DataTelemetrySnapshot } from '@/types';

interface HeaderProps {
  activeTab: string;
  setActiveTab: (tab: string) => void;
  userMode: 'beginner' | 'advanced';
  setUserMode: (mode: 'beginner' | 'advanced') => void;
  bullishCount: number;
  bearishCount: number;
  choppyCount: number;
  theme: 'dark' | 'light';
  toggleTheme: () => void;
}

export const Header: React.FC<HeaderProps> = ({
  activeTab,
  setActiveTab,
  userMode,
  setUserMode,
  bullishCount,
  bearishCount,
  choppyCount,
  theme,
  toggleTheme,
}) => {
  const [istTime, setIstTime] = useState<string>('');
  const [telemetry, setTelemetry] = useState<DataTelemetrySnapshot | null>(null);
  const [showFeedModal, setShowFeedModal] = useState<boolean>(false);
  const [isSyncing, setIsSyncing] = useState<boolean>(false);
  const [upstoxTokenInput, setUpstoxTokenInput] = useState<string>('');
  const [modalFeedback, setModalFeedback] = useState<string>('');

  const fetchTelemetry = () => {
    api.getTelemetry()
      .then((data) => setTelemetry(data))
      .catch(() => {
        setTelemetry((prev) => prev ? { ...prev, status_label: 'DISCONNECTED', is_recommendation_enabled: false } : null);
      });
  };

  useEffect(() => {
    const updateTime = () => {
      const now = new Date();
      // IST is UTC+5:30
      const istString = now.toLocaleTimeString('en-IN', {
        timeZone: 'Asia/Kolkata',
        hour12: false,
        hour: '2-digit',
        minute: '2-digit',
        second: '2-digit',
      });
      setIstTime(istString);
    };
    updateTime();
    const interval = setInterval(updateTime, 1000);
    return () => clearInterval(interval);
  }, []);

  useEffect(() => {
    fetchTelemetry();
    const intv = setInterval(fetchTelemetry, 4000);
    return () => clearInterval(intv);
  }, []);

  const handleToggleFeedMode = async () => {
    const targetMode = telemetry?.active_mode === 'LIVE' ? 'SYNTHETIC_DEMO' : 'LIVE';
    setIsSyncing(true);
    try {
      await api.setMarketMode(targetMode);
      fetchTelemetry();
    } catch (err) {
      console.error('Failed to toggle mode:', err);
    } finally {
      setIsSyncing(false);
    }
  };

  const handleSyncLiveQuotes = async () => {
    setIsSyncing(true);
    setModalFeedback('Syncing live exchange quotes for universe...');
    try {
      const res = await api.syncLiveQuotes();
      fetchTelemetry();
      setModalFeedback(`Successfully synced ${res.synced_instruments || 'all'} live instruments from exchange.`);
    } catch (err) {
      setModalFeedback('Error connecting to exchange. Please retry.');
    } finally {
      setIsSyncing(false);
    }
  };

  const handleSaveUpstoxToken = async () => {
    if (!upstoxTokenInput.trim()) return;
    setIsSyncing(true);
    try {
      await api.setUpstoxCredentials({ access_token: upstoxTokenInput.trim() });
      setModalFeedback('Upstox token activated and LIVE feed connected!');
      setUpstoxTokenInput('');
      fetchTelemetry();
    } catch (err) {
      setModalFeedback('Failed to activate Upstox credentials.');
    } finally {
      setIsSyncing(false);
    }
  };

  const getStatusBadge = () => {
    const status = telemetry?.status_label || 'DEMO FEED';
    switch (status) {
      case 'LIVE FEED':
        return (
          <span className="px-2 py-0.5 text-[10px] rounded font-semibold bg-[#00C076]/20 text-[#00C076] border border-[#00C076]/40 flex items-center gap-1">
            <span className="w-1.5 h-1.5 rounded-full bg-[#00C076] animate-pulse" />
            LIVE FEED
          </span>
        );
      case 'DATA STALE':
        return (
          <span className="px-2 py-0.5 text-[10px] rounded font-semibold bg-[#FBBF24]/20 text-[#FBBF24] border border-[#FBBF24]/40 flex items-center gap-1">
            <span className="w-1.5 h-1.5 rounded-full bg-[#FBBF24]" />
            DATA STALE
          </span>
        );
      case 'MARKET CLOSED':
        return (
          <span className="px-2 py-0.5 text-[10px] rounded font-semibold bg-[#182030] text-[#94A3B8] border border-[#1E2638] flex items-center gap-1">
            <span className="w-1.5 h-1.5 rounded-full bg-[#94A3B8]" />
            MARKET CLOSED
          </span>
        );
      case 'DISCONNECTED':
        return (
          <span className="px-2 py-0.5 text-[10px] rounded font-semibold bg-[#FF3B53]/20 text-[#FF3B53] border border-[#FF3B53]/40 flex items-center gap-1">
            <WifiOff className="w-3 h-3" />
            DISCONNECTED
          </span>
        );
      case 'HISTORICAL REPLAY':
        return (
          <span className="px-2 py-0.5 text-[10px] rounded font-semibold bg-[#38BDF8]/20 text-[#38BDF8] border border-[#38BDF8]/40 flex items-center gap-1">
            HISTORICAL REPLAY
          </span>
        );
      default:
        return (
          <span className="px-2 py-0.5 text-[10px] rounded font-semibold bg-[#121721] text-[#00C076] border border-[#00C076]/30 flex items-center gap-1">
            <span className="w-1.5 h-1.5 rounded-full bg-[#00C076] animate-pulse" />
            DEMO SIMULATION
          </span>
        );
    }
  };

  const getSessionBadge = () => {
    const session = telemetry?.market_session_status || 'CLOSED';
    if (session === 'ACTIVE') {
      return (
        <span className="hidden lg:inline-flex px-1.5 py-0.5 text-[9px] rounded font-mono font-bold bg-[#00C076]/15 text-[#00C076] border border-[#00C076]/30">
          NSE OPEN (09:15–15:30)
        </span>
      );
    }
    if (session === 'PRE_OPEN') {
      return (
        <span className="hidden lg:inline-flex px-1.5 py-0.5 text-[9px] rounded font-mono font-bold bg-[#FBBF24]/15 text-[#FBBF24] border border-[#FBBF24]/30">
          PRE-OPEN (09:00–09:15)
        </span>
      );
    }
    if (session === 'SQUARE_OFF_CUTOFF') {
      return (
        <span className="hidden lg:inline-flex px-1.5 py-0.5 text-[9px] rounded font-mono font-bold bg-[#FF3B53]/15 text-[#FF3B53] border border-[#FF3B53]/30">
          MIS CUTOFF (15:15)
        </span>
      );
    }
    return (
      <span className="hidden lg:inline-flex px-1.5 py-0.5 text-[9px] rounded font-mono text-[#94A3B8] bg-[#182030] border border-[#1E2638]">
        NSE CLOSED
      </span>
    );
  };

  const tabs = [
    { id: 'today', label: 'Today' },
    { id: 'market', label: 'Market Intelligence' },
    { id: 'opportunities', label: 'Opportunities' },
    { id: 'monitor', label: 'Live Monitor' },
    { id: 'journal', label: 'Journal' },
    { id: 'strategylab', label: 'Strategy Lab' },
    { id: 'diagnostics', label: 'Diagnostics & Feed' },
  ];

  return (
    <header className="border-b border-[#1E2638] bg-[#0B0E14] sticky top-0 z-40 px-4 py-2.5">
      <div className="max-w-7xl mx-auto flex flex-col md:flex-row md:items-center justify-between gap-3">
        {/* Brand & Market Status */}
        <div className="flex items-center gap-3">
          <div className="flex items-center gap-2">
            <div className="w-2.5 h-2.5 rounded-full bg-[#00C076] animate-pulse" />
            <h1 className="text-lg font-black tracking-wider text-white flex items-center gap-1.5">
              ORDER<span className="text-[#00C076]">FLOW</span>
              <span className="text-[10px] font-mono font-medium px-1.5 py-0.5 rounded bg-[#182030] text-[#38BDF8] border border-[#1E2638]">
                v5.0
              </span>
            </h1>
          </div>

          {/* Mode Switcher */}
          <div className="flex items-center bg-[#121721] p-0.5 rounded border border-[#1E2638] text-[11px] font-mono">
            <button
              onClick={() => setUserMode('beginner')}
              className={`px-2 py-0.5 rounded transition-all font-semibold ${
                userMode === 'beginner'
                  ? 'bg-[#00C076] text-black shadow-sm'
                  : 'text-[#94A3B8] hover:text-white'
              }`}
              title="Beginner Mode: Plain-English guided decision support without technical jargon"
            >
              Beginner
            </button>
            <button
              onClick={() => setUserMode('advanced')}
              className={`px-2 py-0.5 rounded transition-all font-semibold ${
                userMode === 'advanced'
                  ? 'bg-[#182030] text-[#38BDF8] border border-[#38BDF8]/40 shadow-sm'
                  : 'text-[#94A3B8] hover:text-white'
              }`}
              title="Advanced Mode: Exposes order blocks, liquidity pools, futures OI, and quantitative metrics"
            >
              Advanced
            </button>
          </div>

          <div className="h-4 w-px bg-[#1E2638]" />

          {/* Clock & Status */}
          <div className="flex items-center gap-2 text-xs font-mono text-[#94A3B8]">
            <Clock className="w-3.5 h-3.5 text-[#38BDF8]" />
            <span>{istTime || '09:15:00'} IST</span>
            {getSessionBadge()}
            <button
              onClick={() => setShowFeedModal(true)}
              className="cursor-pointer transition-transform hover:scale-105"
              title="Click to configure Market Feed"
            >
              {getStatusBadge()}
            </button>
            <button
              onClick={handleToggleFeedMode}
              disabled={isSyncing}
              className={`px-2 py-0.5 rounded text-[10px] font-bold transition-all border flex items-center gap-1 ${telemetry?.active_mode === 'LIVE'
                ? 'bg-[#182030] text-[#94A3B8] border-[#1E2638] hover:text-white'
                : 'bg-[#00C076] text-black border-[#00C076] hover:bg-[#00C076]/90 shadow-sm'
                }`}
              title={telemetry?.active_mode === 'LIVE' ? 'Switch back to Demo Simulation' : 'Switch immediately to LIVE FEED'}
            >
              {isSyncing ? (
                <RefreshCw className="w-3 h-3 animate-spin" />
              ) : (
                <Radio className="w-3 h-3" />
              )}
              <span>{telemetry?.active_mode === 'LIVE' ? 'Demo Mode' : 'Go LIVE'}</span>
            </button>
          </div>

          <div className="h-4 w-px bg-[#1E2638] hidden sm:block" />

          {/* Breadth Strip */}
          <div className="hidden sm:flex items-center gap-2 text-xs font-mono">
            <span className="flex items-center gap-1 text-[#00C076]">
              <TrendingUp className="w-3 h-3" /> {bullishCount} Bull
            </span>
            <span className="text-[#94A3B8]">/</span>
            <span className="flex items-center gap-1 text-[#FF3B53]">
              <TrendingDown className="w-3 h-3" /> {bearishCount} Bear
            </span>
            <span className="text-[#94A3B8]">/</span>
            <span className="text-[#FBBF24]">{choppyCount} Choppy</span>
          </div>
        </div>

        {/* Navigation Tabs */}
        <nav className="flex items-center gap-1 overflow-x-auto pb-1 md:pb-0">
          {tabs.map((tab) => {
            const isActive = activeTab === tab.id;
            return (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`px-3 py-1.5 rounded text-xs font-medium whitespace-nowrap transition-all ${isActive
                  ? 'bg-[#182030] text-white border border-[#38BDF8]/40 shadow-sm'
                  : 'text-[#94A3B8] hover:text-white hover:bg-[#121721]'
                  }`}
              >
                {tab.label}
              </button>
            );
          })}

          <button
            onClick={toggleTheme}
            className="p-1.5 ml-1 text-[#94A3B8] hover:text-white rounded hover:bg-[#182030] transition-colors"
            title="Toggle theme"
          >
            {theme === 'dark' ? <Sun className="w-4 h-4 text-[#FBBF24]" /> : <Moon className="w-4 h-4" />}
          </button>
        </nav>
      </div>

      {/* Market Data Feed Configuration Modal */}
      {showFeedModal && (
        <div className="fixed inset-0 z-50 bg-black/70 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-[#121721] border border-[#1E2638] rounded-xl max-w-md w-full p-5 shadow-2xl relative">
            <button
              onClick={() => {
                setShowFeedModal(false);
                setModalFeedback('');
              }}
              className="absolute top-4 right-4 text-[#94A3B8] hover:text-white p-1 rounded hover:bg-[#182030]"
            >
              <X className="w-4 h-4" />
            </button>

            <div className="flex items-center gap-2 mb-3">
              <Radio className="w-5 h-5 text-[#00C076]" />
              <h3 className="text-sm font-bold text-white uppercase tracking-wider">
                Market Data Feed Configuration
              </h3>
            </div>

            <p className="text-xs text-[#94A3B8] mb-4">
              Select between real-time exchange quotes and the deterministic demo simulator.
            </p>

            {/* Mode Selector */}
            <div className="grid grid-cols-2 gap-2 mb-4">
              <button
                onClick={async () => {
                  await api.setMarketMode('LIVE');
                  fetchTelemetry();
                }}
                className={`p-3 rounded-lg border text-left transition-all ${telemetry?.active_mode === 'LIVE'
                  ? 'bg-[#00C076]/15 border-[#00C076] text-white shadow-sm'
                  : 'bg-[#0B0E14] border-[#1E2638] text-[#94A3B8] hover:border-[#38BDF8]'
                  }`}
              >
                <div className="flex items-center justify-between mb-1">
                  <span className="text-xs font-bold text-[#00C076] flex items-center gap-1.5">
                    <span className="w-2 h-2 rounded-full bg-[#00C076] animate-pulse" />
                    LIVE FEED
                  </span>
                  {telemetry?.active_mode === 'LIVE' && <Check className="w-3.5 h-3.5 text-[#00C076]" />}
                </div>
                <div className="text-[10px] text-[#94A3B8]">
                  Real NSE F&amp;O quotes (09:15–15:30 IST)
                </div>
              </button>

              <button
                onClick={async () => {
                  await api.setMarketMode('SYNTHETIC_DEMO');
                  fetchTelemetry();
                }}
                className={`p-3 rounded-lg border text-left transition-all ${telemetry?.active_mode !== 'LIVE'
                  ? 'bg-[#38BDF8]/15 border-[#38BDF8] text-white shadow-sm'
                  : 'bg-[#0B0E14] border-[#1E2638] text-[#94A3B8] hover:border-[#38BDF8]'
                  }`}
              >
                <div className="flex items-center justify-between mb-1">
                  <span className="text-xs font-bold text-[#38BDF8]">
                    DEMO SIMULATION
                  </span>
                  {telemetry?.active_mode !== 'LIVE' && <Check className="w-3.5 h-3.5 text-[#38BDF8]" />}
                </div>
                <div className="text-[10px] text-[#94A3B8]">
                  Offline simulated price excursions
                </div>
              </button>
            </div>

            {/* Instant Sync Action */}
            <div className="bg-[#0B0E14] rounded-lg p-3 border border-[#1E2638] mb-4 space-y-2">
              <div className="flex items-center justify-between text-xs font-mono">
                <span className="text-[#94A3B8]">Instant Exchange Sync:</span>
                <button
                  onClick={handleSyncLiveQuotes}
                  disabled={isSyncing}
                  className="px-2.5 py-1 rounded bg-[#182030] hover:bg-[#38BDF8] text-[#38BDF8] hover:text-black font-bold text-[10px] transition-all flex items-center gap-1"
                >
                  <RefreshCw className={`w-3 h-3 ${isSyncing ? 'animate-spin' : ''}`} />
                  <span>Sync Exchange Now</span>
                </button>
              </div>
              <div className="text-[10px] text-[#94A3B8]">
                Fetches latest official NSE prices, day highs, lows, and volume directly from the exchange.
              </div>
            </div>

            {/* Upstox Access Token Option */}
            <div className="space-y-1.5 mb-3">
              <label className="text-[11px] font-mono text-[#94A3B8] block">
                Upstox API V3 Access Token (Optional for Sub-Second WebSocket):
              </label>
              <div className="flex gap-2">
                <input
                  type="password"
                  placeholder="Paste Upstox access token..."
                  value={upstoxTokenInput}
                  onChange={(e) => setUpstoxTokenInput(e.target.value)}
                  className="flex-1 bg-[#0B0E14] border border-[#1E2638] rounded px-2.5 py-1.5 text-xs text-white font-mono focus:outline-none focus:border-[#38BDF8]"
                />
                <button
                  onClick={handleSaveUpstoxToken}
                  disabled={!upstoxTokenInput.trim() || isSyncing}
                  className="px-3 py-1.5 rounded bg-[#00C076] hover:bg-[#00C076]/90 disabled:opacity-40 text-black font-bold text-xs font-mono transition-all"
                >
                  Activate
                </button>
              </div>
            </div>

            {modalFeedback && (
              <div className="text-[10px] font-mono text-[#00C076] bg-[#00C076]/10 p-2 rounded border border-[#00C076]/20 mb-2">
                {modalFeedback}
              </div>
            )}

            <div className="text-[9px] text-[#94A3B8] font-mono border-t border-[#1E2638] pt-2 flex items-center justify-between">
              <span>NSE Market Hours: 09:15–15:30 IST</span>
              <span className="text-[#38BDF8]">Coverage: {telemetry?.market_coverage_pct || 100}%</span>
            </div>
          </div>
        </div>
      )}
    </header>
  );
};
