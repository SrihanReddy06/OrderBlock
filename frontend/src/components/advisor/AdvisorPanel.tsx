'use client';

import React, { useState, useEffect } from 'react';
import { api } from '@/lib/api';
import { ConditionalTradePlan } from '@/types';
import {
  Wallet,
  ShieldAlert,
  ArrowRight,
  CheckCircle,
  AlertOctagon,
  Percent,
  Calculator,
  Play,
  TrendingUp,
  FileText,
  Clock,
  Sparkles,
  Info,
  ExternalLink,
  ChevronRight,
  X,
  Radio,
  Sliders,
  DollarSign,
  AlertTriangle
} from 'lucide-react';

interface AdvisorPanelProps {
  onStartMonitorTrade?: (plan: ConditionalTradePlan) => void;
  onExecutePaperTrade?: (plan: ConditionalTradePlan) => void;
  initialSymbol?: string | null;
  userMode?: 'beginner' | 'advanced';
}

export const AdvisorPanel: React.FC<AdvisorPanelProps> = ({
  onStartMonitorTrade,
  onExecutePaperTrade,
  initialSymbol,
  userMode = 'beginner',
}) => {
  const [capital, setCapital] = useState<number>(100000);
  const [riskRupees, setRiskRupees] = useState<number>(1000);
  const [riskPct, setRiskPct] = useState<number>(1.0);
  const [minNetRR, setMinNetRR] = useState<number>(1.5);
  const [broker, setBroker] = useState<string>('GROWW');
  const [selectedStrategy, setSelectedStrategy] = useState<string>('MOMENTUM_CONTINUATION');
  const [loading, setLoading] = useState<boolean>(false);
  const [plan, setPlan] = useState<ConditionalTradePlan | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  // Guided Workflow Modal
  const [showWizard, setShowWizard] = useState<boolean>(false);
  const [wizardStep, setWizardStep] = useState<number>(1);
  const [actualFilledPrice, setActualFilledPrice] = useState<string>('');
  const [actualFilledQty, setActualFilledQty] = useState<string>('');

  const capitalPresets = [25000, 50000, 100000, 250000, 500000];

  const handleGeneratePlan = async () => {
    setLoading(true);
    setErrorMsg(null);
    try {
      const res = await api.generatePlan({
        capital,
        risk_rupees: riskRupees,
        risk_pct: riskPct,
        min_net_rr: minNetRR,
        broker,
        strategy: selectedStrategy,
      });
      setPlan(res);
      if (res.recommended_entry_price) {
        setActualFilledPrice(res.recommended_entry_price.toString());
      }
      if (res.allocated_quantity) {
        setActualFilledQty(res.allocated_quantity.toString());
      }
    } catch (err: any) {
      console.error('Failed to generate trade plan', err);
      setErrorMsg(
        err?.response?.data?.detail ||
        err?.message ||
        'Unable to connect to backend server. Ensure FastAPI backend is running on http://localhost:8000.'
      );
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    handleGeneratePlan();
  }, [selectedStrategy]);

  const handleCompleteGuidedEntry = () => {
    if (!plan) return;
    const finalPrice = parseFloat(actualFilledPrice) || plan.recommended_entry_price || 0;
    const finalQty = parseInt(actualFilledQty) || plan.allocated_quantity || 1;

    if (onStartMonitorTrade) {
      onStartMonitorTrade({
        ...plan,
        recommended_entry_price: finalPrice,
        allocated_quantity: finalQty
      });
    }
    setShowWizard(false);
  };

  const getDecisionBadge = () => {
    const decision = plan?.decision || (plan?.is_no_trade ? 'NO_TRADE' : 'WAIT_FOR_ENTRY');
    switch (decision) {
      case 'TRADE_OPPORTUNITY':
      case 'ENTRY_CONDITIONS_MET':
        return (
          <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-[#00C076]/20 border border-[#00C076] text-[#00C076] font-bold text-xs uppercase tracking-wider animate-pulse">
            <span className="w-2.5 h-2.5 rounded-full bg-[#00C076]" />
            <span>Ready to Buy — Breakout Confirmed</span>
          </div>
        );
      case 'WAIT_FOR_ENTRY':
        return (
          <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-[#FBBF24]/20 border border-[#FBBF24] text-[#FBBF24] font-bold text-xs uppercase tracking-wider">
            <Clock className="w-3.5 h-3.5" />
            <span>Wait for Breakout Trigger</span>
          </div>
        );
      case 'STRATEGY_SUSPENDED':
        return (
          <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-[#FF3B53]/20 border border-[#FF3B53] text-[#FF3B53] font-bold text-xs uppercase tracking-wider">
            <ShieldAlert className="w-3.5 h-3.5" />
            <span>Strategy Suspended — Fee Drag Protection</span>
          </div>
        );
      case 'MARKET_CLOSED':
        return (
          <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-[#182030] border border-[#1E2638] text-[#94A3B8] font-bold text-xs uppercase tracking-wider">
            <Clock className="w-3.5 h-3.5" />
            <span>Market Closing Cutoff (Past 14:45 IST)</span>
          </div>
        );
      case 'DATA_UNAVAILABLE':
        return (
          <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-[#FF3B53]/20 border border-[#FF3B53] text-[#FF3B53] font-bold text-xs uppercase tracking-wider">
            <AlertOctagon className="w-3.5 h-3.5" />
            <span>Data Feed Unavailable</span>
          </div>
        );
      case 'STRATEGY_NOT_VALIDATED':
        return (
          <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-[#FF3B53]/20 border border-[#FF3B53]/50 text-[#FF3B53] font-bold text-xs uppercase tracking-wider">
            <ShieldAlert className="w-3.5 h-3.5" />
            <span>Strategy Not Approved — Capital Protected</span>
          </div>
        );
      default:
        return (
          <div className="flex items-center gap-2 px-3 py-1.5 rounded-lg bg-[#182030] border border-[#1E2638] text-[#94A3B8] font-bold text-xs uppercase tracking-wider">
            <AlertOctagon className="w-3.5 h-3.5 text-[#FBBF24]" />
            <span>NO TRADE — Capital Preserved</span>
          </div>
        );
    }
  };

  return (
    <div className="space-y-4">
      {/* Configuration Header Card */}
      <div className="bg-[#121721] border border-[#1E2638] rounded-xl p-4 shadow-xl">
        <div className="flex flex-col md:flex-row md:items-center justify-between gap-3 mb-3">
          <div>
            <div className="flex items-center gap-2 mb-1">
              <span className="p-1 rounded bg-[#00C076]/10 text-[#00C076] border border-[#00C076]/30">
                <Sparkles className="w-4 h-4" />
              </span>
              <h2 className="text-sm font-bold text-white uppercase tracking-wider">
                Personal Intraday Trade Advisor
              </h2>
              <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-[#182030] text-[#38BDF8] border border-[#1E2638]">
                {userMode === 'beginner' ? 'Beginner Mode' : 'Advanced Mode'}
              </span>
            </div>
            <p className="text-xs text-[#94A3B8]">
              {userMode === 'beginner'
                ? 'Configure your capital and maximum risk. The advisor scans the market, calculates exact share quantity, Groww fees, and gives you a clear decision.'
                : 'Scans complete NSE F&O universe. Integrates Market X-Ray regime, Sector Flow, Order Blocks, and Groww brokerage math.'}
            </p>
          </div>

          <div className="flex items-center gap-2">
            <button
              onClick={handleGeneratePlan}
              disabled={loading}
              className="bg-[#00C076] hover:bg-[#00C076]/90 disabled:opacity-50 text-black text-xs font-bold px-4 py-2 rounded-lg flex items-center justify-center gap-1.5 transition-all shadow-md font-mono"
            >
              {loading ? 'Evaluating...' : 'Scan Market for Me'}
            </button>
          </div>
        </div>

        {/* Inputs Grid */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3 pt-3 border-t border-[#1E2638] text-xs font-mono">
          {/* Capital */}
          <div>
            <label className="text-[#94A3B8] block mb-1">Available Capital (₹)</label>
            <input
              type="number"
              value={capital}
              onChange={(e) => setCapital(Number(e.target.value))}
              className="bg-[#0B0E14] border border-[#1E2638] focus:border-[#38BDF8] rounded px-2.5 py-1.5 text-white w-full text-xs font-mono"
            />
            <div className="flex items-center gap-1 mt-1.5 overflow-x-auto">
              {capitalPresets.map((preset) => (
                <button
                  key={preset}
                  onClick={() => setCapital(preset)}
                  className={`px-1.5 py-0.5 rounded text-[10px] border transition-all ${
                    capital === preset
                      ? 'bg-[#38BDF8]/20 border-[#38BDF8] text-white font-bold'
                      : 'bg-[#0B0E14] border-[#1E2638] text-[#94A3B8] hover:text-white'
                  }`}
                >
                  ₹{preset}
                </button>
              ))}
            </div>
          </div>

          {/* Max Risk in Rupees */}
          <div>
            <label className="text-[#94A3B8] block mb-1">Max Acceptable Loss (₹)</label>
            <input
              type="number"
              value={riskRupees}
              onChange={(e) => {
                const val = Number(e.target.value);
                setRiskRupees(val);
                setRiskPct(roundToTwo((val / capital) * 100));
              }}
              className="bg-[#0B0E14] border border-[#1E2638] focus:border-[#38BDF8] rounded px-2.5 py-1.5 text-white w-full text-xs font-mono"
            />
            <span className="text-[10px] text-[#94A3B8] mt-1 block">
              Approx {((riskRupees / Math.max(1, capital)) * 100).toFixed(1)}% of your capital
            </span>
          </div>

          {/* Strategy Selection */}
          <div>
            <label className="text-[#94A3B8] block mb-1">Trading Strategy</label>
            {userMode === 'beginner' ? (
              <div className="bg-[#0B0E14] border border-[#1E2638] rounded px-2.5 py-1.5 text-white w-full text-xs font-mono flex items-center justify-between">
                <span className="text-[#00C076] font-bold">Momentum Continuation</span>
                <span className="text-[10px] text-[#00C076] px-1.5 py-0.5 rounded bg-[#00C076]/10 border border-[#00C076]/30">Approved Paper</span>
              </div>
            ) : (
              <select
                value={selectedStrategy}
                onChange={(e) => setSelectedStrategy(e.target.value)}
                className="bg-[#0B0E14] border border-[#1E2638] focus:border-[#38BDF8] rounded px-2.5 py-1.5 text-white w-full text-xs font-mono"
              >
                <option value="MOMENTUM_CONTINUATION">Momentum Continuation (Approved for Paper)</option>
                <option value="OB_RETEST">Order Block Retest (Suspended)</option>
                <option value="VWAP_PULLBACK">VWAP Pullback (Suspended)</option>
                <option value="SECTOR_MOMENTUM">Sector Momentum (Suspended)</option>
                <option value="ORB">Opening Range Breakout (Suspended)</option>
                <option value="LIQUIDITY_SWEEP">Liquidity Sweep (Suspended)</option>
              </select>
            )}
            <span className="text-[10px] text-[#94A3B8] mt-1 block font-mono flex items-center gap-1">
              {selectedStrategy === 'MOMENTUM_CONTINUATION' ? (
                <>
                  <CheckCircle className="w-3 h-3 text-[#00C076]" />
                  <span className="text-[#00C076]">Validated Statistical Edge (+₹29.45/trade)</span>
                </>
              ) : (
                <>
                  <ShieldAlert className="w-3 h-3 text-[#FF3B53]" />
                  <span className="text-[#FF3B53]">Suspended — Statutory Fee Drag Protection</span>
                </>
              )}
            </span>
          </div>

          {/* Brokerage Platform */}
          <div>
            <label className="text-[#94A3B8] block mb-1">Broker Platform</label>
            <select
              value={broker}
              onChange={(e) => setBroker(e.target.value)}
              className="bg-[#0B0E14] border border-[#1E2638] focus:border-[#38BDF8] rounded px-2.5 py-1.5 text-white w-full text-xs font-mono"
            >
              <option value="GROWW">Groww (0.05% Intraday or ₹20 Cap)</option>
              <option value="ZERODHA">Zerodha (0.03% or ₹20 Cap)</option>
              <option value="UPSTOX">Upstox (0.05% or ₹20 Cap)</option>
              <option value="DHAN">Dhan (0.03% or ₹20 Cap)</option>
            </select>
            <span className="text-[10px] text-[#94A3B8] mt-1 block">
              Includes STT, GST, IPFT &amp; stamp duty
            </span>
          </div>
        </div>
      </div>

      {/* Backend Unreachable Alert */}
      {errorMsg && (
        <div className="bg-[#FF3B53]/10 border border-[#FF3B53]/40 rounded-xl p-4 text-xs font-mono text-[#FF3B53] flex flex-col sm:flex-row sm:items-center justify-between gap-3">
          <div className="flex items-center gap-2">
            <AlertOctagon className="w-4 h-4 shrink-0" />
            <span>{errorMsg}</span>
          </div>
          <button
            onClick={handleGeneratePlan}
            className="px-3 py-1.5 bg-[#FF3B53]/20 hover:bg-[#FF3B53]/30 border border-[#FF3B53]/50 rounded text-white text-[11px] font-bold tracking-wider self-start sm:self-auto transition-all"
          >
            Retry Connection
          </button>
        </div>
      )}

      {/* Plan Evaluation Output */}
      {plan && (
        <div className="space-y-4">
          {/* Decision Status Strip */}
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 bg-[#121721] border border-[#1E2638] p-3.5 rounded-xl">
            <div className="flex items-center gap-3">
              <span className="text-xs font-mono text-[#94A3B8]">CURRENT DECISION:</span>
              {getDecisionBadge()}
            </div>

            {!plan.is_no_trade && (
              <div className="flex items-center gap-2">
                <button
                  onClick={() => {
                    setWizardStep(1);
                    setShowWizard(true);
                  }}
                  className="bg-[#00C076] hover:bg-[#00C076]/90 text-black px-4 py-1.5 rounded-lg text-xs font-bold flex items-center gap-1.5 shadow-md transition-all font-mono"
                >
                  <Play className="w-3.5 h-3.5 fill-black" />
                  <span>Start Guided Trade</span>
                </button>
                {onExecutePaperTrade && (
                  <button
                    onClick={() => onExecutePaperTrade(plan)}
                    className="bg-[#182030] hover:bg-[#38BDF8] text-[#38BDF8] hover:text-black border border-[#38BDF8]/40 px-3 py-1.5 rounded-lg text-xs font-bold transition-all font-mono"
                  >
                    Simulate in Paper
                  </button>
                )}
              </div>
            )}
          </div>

          {/* Plain-English Summary Banner */}
          <div className="bg-[#0B0E14] border border-[#1E2638] rounded-xl p-4">
            <div className="flex items-start gap-3">
              <Info className="w-5 h-5 text-[#38BDF8] shrink-0 mt-0.5" />
              <div className="space-y-1">
                <h3 className="text-xs font-bold text-white uppercase tracking-wider font-mono">
                  {plan.is_no_trade ? 'Advisory Notice' : `Trading Plan: ${plan.symbol} (${plan.company_name})`}
                </h3>
                <p className="text-xs text-[#CBD5E1] leading-relaxed">
                  {plan.plain_english_summary || plan.rejection_reasons[0]}
                </p>
              </div>
            </div>
          </div>

          {/* When NO TRADE: Rejection Explanations in Plain English */}
          {plan.is_no_trade ? (
            <div className="bg-[#121721] border border-[#1E2638] rounded-xl p-5 space-y-3">
              <div className="flex items-center gap-2 text-xs font-mono text-[#FBBF24]">
                <AlertTriangle className="w-4 h-4" />
                <span className="font-bold uppercase tracking-wider">Why We Did Not Take a Trade:</span>
              </div>
              <ul className="space-y-2 text-xs text-[#94A3B8] font-mono">
                {plan.rejection_reasons.map((rej, idx) => (
                  <li key={idx} className="flex items-start gap-2 bg-[#0B0E14] p-2.5 rounded border border-[#1E2638]">
                    <span className="text-[#FF3B53] font-bold">•</span>
                    <span>{rej}</span>
                  </li>
                ))}
              </ul>
              <p className="text-[11px] text-[#64748B] pt-2 border-t border-[#1E2638]">
                Preserving capital is the highest priority. When market conditions, sector flow, or risk limits do not align, staying in cash protects your balance.
              </p>

              {/* Rejection Diagnostics Breakdown */}
              {plan.rejection_diagnostics && (
                <div className="mt-3 pt-3 border-t border-[#1E2638] space-y-2.5">
                  <div className="flex items-center justify-between">
                    <span className="text-[10px] font-bold uppercase tracking-wider text-[#38BDF8] font-mono">
                      Quant Funnel Rejection Diagnostics:
                    </span>
                    <span className="text-[10px] text-[#94A3B8] font-mono">
                      Scanned {plan.rejection_diagnostics.total_stocks_scanned} Universe Equities
                    </span>
                  </div>
                  <div className="grid grid-cols-2 sm:grid-cols-4 gap-2 font-mono text-[11px]">
                    <div className="bg-[#0B0E14] p-2 rounded border border-[#1E2638]">
                      <span className="text-[#94A3B8] block text-[9px]">AFFORDABLE</span>
                      <strong className="text-white">{plan.rejection_diagnostics.stocks_affordable}</strong>
                    </div>
                    <div className="bg-[#0B0E14] p-2 rounded border border-[#1E2638]">
                      <span className="text-[#94A3B8] block text-[9px]">VALID SETUPS</span>
                      <strong className="text-[#00C076]">{plan.rejection_diagnostics.stocks_with_valid_setups}</strong>
                    </div>
                    <div className="bg-[#0B0E14] p-2 rounded border border-[#1E2638]">
                      <span className="text-[#94A3B8] block text-[9px]">FEE/RR DRAG REJECTS</span>
                      <strong className="text-[#FBBF24]">{plan.rejection_diagnostics.rejected_by_trading_charges}</strong>
                    </div>
                    <div className="bg-[#0B0E14] p-2 rounded border border-[#1E2638]">
                      <span className="text-[#94A3B8] block text-[9px]">REGIME REJECTS</span>
                      <strong className="text-[#FF3B53]">{plan.rejection_diagnostics.rejected_by_market_conditions}</strong>
                    </div>
                  </div>

                  {plan.rejection_diagnostics.closest_rejected_setups && plan.rejection_diagnostics.closest_rejected_setups.length > 0 && (
                    <div className="mt-2 space-y-1">
                      <span className="text-[10px] text-[#94A3B8] block font-mono">Closest Setups Analyzed:</span>
                      <div className="space-y-1 font-mono text-[11px]">
                        {plan.rejection_diagnostics.closest_rejected_setups.map((c, i) => (
                          <div key={i} className="flex items-center justify-between bg-[#0B0E14] px-2 py-1 rounded border border-[#1E2638]">
                            <span className="font-bold text-white">{c.symbol} (₹{c.price})</span>
                            <span className="text-[#FBBF24] text-[10px]">{c.reason}</span>
                          </div>
                        ))}
                      </div>
                    </div>
                  )}
                </div>
              )}
            </div>
          ) : (
            /* Valid Opportunity Display */
            <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
              {/* Left Column: Core Trade Parameters */}
              <div className="lg:col-span-2 bg-[#121721] border border-[#1E2638] rounded-xl p-5 space-y-4">
                <div className="flex items-center justify-between border-b border-[#1E2638] pb-3">
                  <div>
                    <span className="text-[10px] font-mono px-2 py-0.5 rounded bg-[#00C076]/15 text-[#00C076] font-bold border border-[#00C076]/30">
                      CASH EQUITY INTRADAY
                    </span>
                    <h3 className="text-lg font-black text-white mt-1">
                      {plan.symbol} <span className="text-xs text-[#94A3B8] font-normal font-sans">({plan.company_name})</span>
                    </h3>
                  </div>
                  <div className="text-right">
                    <span className="text-[10px] text-[#94A3B8] block">SECTOR</span>
                    <span className="text-xs font-mono font-bold text-[#38BDF8]">{plan.sector}</span>
                  </div>
                </div>

                {/* Numbers Grid */}
                <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 font-mono">
                  <div className="bg-[#0B0E14] p-3 rounded-lg border border-[#1E2638]">
                    <span className="text-[10px] text-[#94A3B8] block">BUY PRICE (ENTRY)</span>
                    <span className="text-sm font-bold text-white">₹{plan.recommended_entry_price?.toFixed(2)}</span>
                  </div>
                  <div className="bg-[#0B0E14] p-3 rounded-lg border border-[#1E2638]">
                    <span className="text-[10px] text-[#94A3B8] block">TARGET (EXIT)</span>
                    <span className="text-sm font-bold text-[#00C076]">₹{plan.target_selling_price?.toFixed(2)}</span>
                  </div>
                  <div className="bg-[#0B0E14] p-3 rounded-lg border border-[#1E2638]">
                    <span className="text-[10px] text-[#94A3B8] block">STOP-LOSS</span>
                    <span className="text-sm font-bold text-[#FF3B53]">₹{plan.stop_loss_price?.toFixed(2)}</span>
                  </div>
                  <div className="bg-[#0B0E14] p-3 rounded-lg border border-[#1E2638]">
                    <span className="text-[10px] text-[#94A3B8] block">QUANTITY</span>
                    <span className="text-sm font-bold text-[#38BDF8]">{plan.allocated_quantity} Share(s)</span>
                  </div>
                </div>

                {/* Rupee Profit & Loss Summary */}
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 font-mono text-xs">
                  <div className="bg-[#00C076]/10 border border-[#00C076]/30 p-3 rounded-lg">
                    <span className="text-[10px] text-[#00C076] font-bold block">ESTIMATED NET PROFIT</span>
                    <span className="text-base font-black text-[#00C076]">+₹{plan.net_potential_profit?.toFixed(2)}</span>
                    <span className="text-[9px] text-[#94A3B8] block mt-0.5">After all Groww fees &amp; taxes</span>
                  </div>
                  <div className="bg-[#FF3B53]/10 border border-[#FF3B53]/30 p-3 rounded-lg">
                    <span className="text-[10px] text-[#FF3B53] font-bold block">MAX LOSS AT STOP</span>
                    <span className="text-base font-black text-[#FF3B53]">-₹{plan.estimated_sl_cost?.toFixed(2)}</span>
                    <span className="text-[9px] text-[#94A3B8] block mt-0.5">Strictly within ₹{riskRupees} risk limit</span>
                  </div>
                  <div className="bg-[#182030] border border-[#1E2638] p-3 rounded-lg">
                    <span className="text-[10px] text-[#94A3B8] font-bold block">NET RISK-TO-REWARD</span>
                    <span className="text-base font-black text-[#38BDF8]">{plan.net_risk_reward?.toFixed(2)}:1</span>
                    <span className="text-[9px] text-[#94A3B8] block mt-0.5">Breakeven: ₹{plan.break_even_price?.toFixed(2)}</span>
                  </div>
                </div>

                {/* Entry Rules */}
                <div className="space-y-1.5 pt-2">
                  <span className="text-xs font-bold text-white uppercase tracking-wider font-mono">
                    Entry &amp; Confirmation Checklist:
                  </span>
                  <ul className="space-y-1.5 text-xs text-[#CBD5E1]">
                    {plan.entry_confirmation_conditions.map((cond, idx) => (
                      <li key={idx} className="flex items-start gap-2 bg-[#0B0E14] p-2 rounded border border-[#1E2638] font-mono text-[11px]">
                        <CheckCircle className="w-3.5 h-3.5 text-[#00C076] shrink-0 mt-0.5" />
                        <span>{cond}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              </div>

              {/* Right Column: Reasoning & Alternative Setups */}
              <div className="space-y-4">
                {/* Why Selected */}
                <div className="bg-[#121721] border border-[#1E2638] rounded-xl p-4 space-y-2.5">
                  <span className="text-xs font-bold text-white uppercase tracking-wider font-mono block">
                    Why This Stock Qualified:
                  </span>
                  <ul className="space-y-2 text-xs text-[#94A3B8]">
                    {plan.reasons_for_selection.map((reason, idx) => (
                      <li key={idx} className="flex items-start gap-1.5 text-[11px] leading-relaxed">
                        <span className="text-[#38BDF8] font-bold">•</span>
                        <span>{reason}</span>
                      </li>
                    ))}
                  </ul>
                </div>

                {/* Alternative Setups */}
                {plan.alternative_setups && plan.alternative_setups.length > 0 && (
                  <div className="bg-[#121721] border border-[#1E2638] rounded-xl p-4 space-y-2">
                    <span className="text-xs font-bold text-white uppercase tracking-wider font-mono block">
                      Alternative Valid Setups:
                    </span>
                    <div className="space-y-1.5 font-mono text-xs">
                      {plan.alternative_setups.map((alt, idx) => (
                        <div key={idx} className="flex items-center justify-between p-2 rounded bg-[#0B0E14] border border-[#1E2638]">
                          <div>
                            <span className="font-bold text-white">{alt.symbol}</span>
                            <span className="text-[10px] text-[#94A3B8] block">Entry: ₹{alt.entry_price.toFixed(2)}</span>
                          </div>
                          <div className="text-right">
                            <span className="text-[#00C076] font-bold">+₹{alt.net_profit.toFixed(2)}</span>
                            <span className="text-[10px] text-[#38BDF8] block">R:R {alt.net_risk_reward.toFixed(1)}:1</span>
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}
              </div>
            </div>
          )}
        </div>
      )}

      {/* 10-Step Interactive Guided Execution Wizard Modal */}
      {showWizard && plan && (
        <div className="fixed inset-0 z-50 bg-black/80 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-[#121721] border border-[#1E2638] rounded-2xl max-w-lg w-full p-6 shadow-2xl relative space-y-5">
            <button
              onClick={() => setShowWizard(false)}
              className="absolute top-4 right-4 text-[#94A3B8] hover:text-white p-1 rounded hover:bg-[#182030]"
            >
              <X className="w-5 h-5" />
            </button>

            {/* Wizard Header */}
            <div>
              <span className="text-[10px] font-mono font-bold text-[#00C076] uppercase tracking-wider block">
                Guided Execution Workflow (Step {wizardStep} of 3)
              </span>
              <h3 className="text-base font-bold text-white mt-1">
                {wizardStep === 1 && `Step 1: Understand ${plan.symbol} Plan`}
                {wizardStep === 2 && 'Step 2: Enter Order in Broker App'}
                {wizardStep === 3 && 'Step 3: Confirm Executed Fill'}
              </h3>
            </div>

            {/* Wizard Step 1: Explanation & Net Rupee PnL */}
            {wizardStep === 1 && (
              <div className="space-y-4 text-xs font-mono">
                <div className="bg-[#0B0E14] p-3.5 rounded-lg border border-[#1E2638] space-y-2">
                  <div className="flex justify-between">
                    <span className="text-[#94A3B8]">Stock:</span>
                    <strong className="text-white">{plan.symbol} ({plan.company_name})</strong>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-[#94A3B8]">Quantity to Buy:</span>
                    <strong className="text-[#38BDF8]">{plan.allocated_quantity} Share(s)</strong>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-[#94A3B8]">Capital Required:</span>
                    <strong className="text-white">₹{plan.investment_required?.toFixed(2)}</strong>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-[#94A3B8]">Target Selling Price:</span>
                    <strong className="text-[#00C076]">₹{plan.target_selling_price?.toFixed(2)}</strong>
                  </div>
                  <div className="flex justify-between">
                    <span className="text-[#94A3B8]">Stop-Loss Level:</span>
                    <strong className="text-[#FF3B53]">₹{plan.stop_loss_price?.toFixed(2)}</strong>
                  </div>
                </div>

                <div className="p-3 rounded-lg bg-[#00C076]/10 border border-[#00C076]/30">
                  <span className="text-[#00C076] font-bold block mb-1">Financial Outcome Summary:</span>
                  <p className="text-[#CBD5E1] text-[11px] leading-relaxed">
                    If Target is reached, you gain <strong className="text-[#00C076]">+₹{plan.net_potential_profit?.toFixed(2)}</strong> net.
                    If Stop-Loss is hit, your loss is strictly capped at <strong className="text-[#FF3B53]">-₹{plan.estimated_sl_cost?.toFixed(2)}</strong>.
                  </p>
                </div>

                <button
                  onClick={() => setWizardStep(2)}
                  className="w-full py-2.5 rounded-lg bg-[#00C076] hover:bg-[#00C076]/90 text-black font-bold text-xs flex items-center justify-center gap-1.5 shadow-md"
                >
                  <span>Next: How to Place Order</span>
                  <ArrowRight className="w-4 h-4" />
                </button>
              </div>
            )}

            {/* Wizard Step 2: Step-by-Step Broker Guide */}
            {wizardStep === 2 && (
              <div className="space-y-4 text-xs font-mono">
                <p className="text-[#94A3B8] text-[11px]">
                  Open your <strong>Groww</strong>, <strong>Zerodha</strong>, or <strong>Upstox</strong> app and enter these exact parameters:
                </p>

                <div className="bg-[#0B0E14] p-3 rounded-lg border border-[#1E2638] space-y-2 text-[11px]">
                  {plan.step_by_step_broker_guide && plan.step_by_step_broker_guide.map((step, idx) => (
                    <div key={idx} className="flex items-start gap-2 text-[#CBD5E1]">
                      <span className="text-[#00C076] font-bold">✓</span>
                      <span>{step}</span>
                    </div>
                  ))}
                </div>

                <div className="flex gap-2">
                  <button
                    onClick={() => setWizardStep(1)}
                    className="flex-1 py-2.5 rounded-lg bg-[#182030] text-[#94A3B8] hover:text-white font-bold text-xs"
                  >
                    Back
                  </button>
                  <button
                    onClick={() => setWizardStep(3)}
                    className="flex-1 py-2.5 rounded-lg bg-[#00C076] hover:bg-[#00C076]/90 text-black font-bold text-xs flex items-center justify-center gap-1.5"
                  >
                    <span>I Placed the Order</span>
                    <ArrowRight className="w-4 h-4" />
                  </button>
                </div>
              </div>
            )}

            {/* Wizard Step 3: Execution Confirmation & Handover to Live Monitor */}
            {wizardStep === 3 && (
              <div className="space-y-4 text-xs font-mono">
                <p className="text-[#CBD5E1] text-[11px]">
                  Confirm the actual executed price and quantity from your broker order book:
                </p>

                <div className="grid grid-cols-2 gap-3">
                  <div>
                    <label className="text-[#94A3B8] block mb-1">Executed Price (₹):</label>
                    <input
                      type="number"
                      step="0.05"
                      value={actualFilledPrice}
                      onChange={(e) => setActualFilledPrice(e.target.value)}
                      className="bg-[#0B0E14] border border-[#1E2638] focus:border-[#38BDF8] rounded px-2.5 py-1.5 text-white w-full text-xs font-mono"
                    />
                  </div>
                  <div>
                    <label className="text-[#94A3B8] block mb-1">Executed Quantity:</label>
                    <input
                      type="number"
                      value={actualFilledQty}
                      onChange={(e) => setActualFilledQty(e.target.value)}
                      className="bg-[#0B0E14] border border-[#1E2638] focus:border-[#38BDF8] rounded px-2.5 py-1.5 text-white w-full text-xs font-mono"
                    />
                  </div>
                </div>

                <div className="p-3 rounded-lg bg-[#182030] border border-[#1E2638] text-[11px] text-[#94A3B8]">
                  Clicking activate transfers this position to <strong>Live Monitor</strong>, where exit alerts (Target, Stop-Loss, or 15:15 IST deadline) will notify you automatically.
                </div>

                <div className="flex gap-2">
                  <button
                    onClick={() => setWizardStep(2)}
                    className="flex-1 py-2.5 rounded-lg bg-[#182030] text-[#94A3B8] hover:text-white font-bold text-xs"
                  >
                    Back
                  </button>
                  <button
                    onClick={handleCompleteGuidedEntry}
                    className="flex-1 py-2.5 rounded-lg bg-[#00C076] hover:bg-[#00C076]/90 text-black font-bold text-xs flex items-center justify-center gap-1.5 shadow-md"
                  >
                    <span>Activate Live Monitor</span>
                    <Play className="w-3.5 h-3.5 fill-black" />
                  </button>
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};

function roundToTwo(num: number): number {
  return Math.round((num + Number.EPSILON) * 100) / 100;
}
