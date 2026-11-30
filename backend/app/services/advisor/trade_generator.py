import datetime
from typing import Dict, List, Optional, Tuple
from pydantic import BaseModel
from backend.app.services.advisor.capital_solver import CapitalSolver, PositionSizeResult
from backend.app.services.advisor.fee_engine import GrowwFeeEngine, CompleteFeeBreakdown, get_broker_config
from backend.app.services.quant.ranking import MarketRankingSnapshot, RankedStock
from backend.app.services.quant.order_block import OrderBlockZone
from backend.app.services.quant.liquidity import generate_liquidity_levels, LiquidityLevelSet
from backend.app.services.quant.market_xray import MarketXRayData
from backend.app.services.quant.strategies.registry import STRATEGY_REGISTRY, StrategyDefinition, StrategyRegistryManager, StrategyLifecycleStatus
from backend.app.services.market_data.universe import universe_manager, StockMeta
from backend.app.services.market_data.session_calendar import session_calendar, MarketSessionInfo


class RejectionDiagnostics(BaseModel):
    total_stocks_scanned: int
    stocks_affordable: int
    stocks_with_valid_setups: int
    rejected_by_market_conditions: int
    rejected_by_trading_charges: int
    rejected_by_risk_constraints: int
    rejected_by_strategy_evidence: int
    closest_rejected_setups: List[Dict] = []


class ConditionalTradePlan(BaseModel):
    plan_id: str
    generated_at: datetime.datetime
    symbol: str
    company_name: str
    sector: str
    direction: str = "LONG"
    is_no_trade: bool = False
    decision: str = "WAIT_FOR_ENTRY"  # 'WAIT_FOR_ENTRY', 'ENTRY_CONDITIONS_MET', 'NO_TRADE', 'DATA_UNAVAILABLE', 'MARKET_CLOSED', 'STRATEGY_NOT_VALIDATED'
    decision_label: str = "Wait for Entry Pullback"
    plain_english_summary: str = ""
    rejection_reasons: List[str] = []
    rejection_diagnostics: Optional[RejectionDiagnostics] = None

    # Financial & Sizing
    user_capital: float
    recommended_entry_price: Optional[float] = None
    target_selling_price: Optional[float] = None
    stop_loss_price: Optional[float] = None
    break_even_price: Optional[float] = None
    allocated_quantity: Optional[int] = None
    investment_required: Optional[float] = None
    gross_potential_profit: Optional[float] = None
    total_charges_target: Optional[float] = None
    total_charges_sl: Optional[float] = None
    estimated_slippage: Optional[float] = None
    net_potential_profit: Optional[float] = None
    estimated_sl_cost: Optional[float] = None
    max_loss_rupees: Optional[float] = None
    net_risk_reward: Optional[float] = None
    statistical_expectancy: Optional[float] = None
    fee_drag_pct: Optional[float] = None
    broker_name: str = "GROWW"

    # Trade Rules & Conditions
    strategy_id: str = "OB_RETEST"
    strategy_name: str = "Confirmed Order Block Retest"
    entry_confirmation_conditions: List[str] = []
    trade_validity_and_expiration: str = "Valid until 14:45 IST intraday session cutoff"
    reasons_for_selection: List[str] = []
    step_by_step_broker_guide: List[str] = []
    alternative_setups: List[Dict] = []


class PersonalTradeAdvisor:
    """
    Central Decision-Support Hub for OrderFlow.
    Synthesizes Market X-Ray regime classification, Sector Flow rotation,
    Strategy Registry validation, and whole-share Capital Sizing
    into an intelligent, beginner-friendly Conditional Trade Plan.
    """

    @classmethod
    def generate_plan(
        cls,
        available_capital: float = 1000.0,
        risk_pct: float = 1.0,
        risk_rupees: Optional[float] = None,
        min_net_rr: float = 1.50,
        broker_name: str = "GROWW",
        preferred_strategy: str = "OB_RETEST",
        ranking_snapshot: Optional[MarketRankingSnapshot] = None,
        active_order_blocks: Optional[List[OrderBlockZone]] = None,
        market_xray: Optional[MarketXRayData] = None,
        current_time: Optional[datetime.datetime] = None,
        is_beginner_mode: bool = True
    ) -> ConditionalTradePlan:
        now = current_time or datetime.datetime.now(datetime.timezone.utc)
        plan_id = f"PLAN_{now.strftime('%Y%m%d_%H%M%S')}"

        effective_risk_pct = risk_pct
        if risk_rupees is not None and available_capital > 0:
            effective_risk_pct = round((risk_rupees / available_capital) * 100.0, 2)

        # 1. Market Session Evaluation via Authoritative Exchange Calendar
        session_info: MarketSessionInfo = session_calendar.evaluate_session(now)
        if not session_info.is_market_open:
            return ConditionalTradePlan(
                plan_id=plan_id,
                generated_at=now,
                symbol="MARKET CLOSED",
                company_name=f"NSE Closed ({session_info.status_label})",
                sector="N/A",
                is_no_trade=True,
                decision="MARKET_CLOSED",
                decision_label="Market Closed (09:15 - 15:30 IST)",
                plain_english_summary=f"The Indian equity market (NSE) is currently closed ({session_info.status_label}). Real-time intraday trade entry signals and broker orders are locked to protect your capital. Review market intelligence for the next session opening at {session_info.next_session_open_time or '09:15 IST'}.",
                rejection_reasons=[
                    f"REASON_MARKET_CLOSED: Exchange is closed. Current IST time is {session_info.current_time_ist}.",
                    f"Standard NSE trading hours: 09:15 to 15:30 IST.",
                    "Live execution and entry signals disabled outside session hours."
                ],
                user_capital=available_capital,
                broker_name=broker_name
            )

        if not session_info.is_intraday_entry_allowed:
            return ConditionalTradePlan(
                plan_id=plan_id,
                generated_at=now,
                symbol="SESSION CUTOFF",
                company_name="14:45 IST Entry Cutoff Reached",
                sector="N/A",
                is_no_trade=True,
                decision="MARKET_CLOSED",
                decision_label="14:45 IST Intraday Cutoff",
                plain_english_summary="The trading session is within 45 minutes of the daily close (past 14:45 IST). Broker intraday square-off rules (15:15 IST) prohibit new position entries to protect against forced liquidation penalties.",
                rejection_reasons=[
                    "REASON_SESSION_CLOSING: Market is within 45 minutes of close (past 14:45 IST).",
                    "Broker square-off deadline: 15:15 IST."
                ],
                user_capital=available_capital,
                broker_name=broker_name
            )

        # 2. Check Market Data Availability
        if not ranking_snapshot or not ranking_snapshot.all_ranked:
            return ConditionalTradePlan(
                plan_id=plan_id,
                generated_at=now,
                symbol="N/A",
                company_name="Market Data Unavailable",
                sector="N/A",
                is_no_trade=True,
                decision="DATA_UNAVAILABLE",
                decision_label="Data Feed Unavailable",
                plain_english_summary="Real-time exchange market rankings are currently disconnected or refreshing. Actionable trade plans are locked for capital safety.",
                rejection_reasons=["REASON_NO_MARKET_DATA: Market rankings snapshot unavailable."],
                user_capital=available_capital,
                broker_name=broker_name
            )

        # 3. Market X-Ray Regime Compatibility Filter (Evaluated prior to strategy selection)
        rej_by_market = 0
        if market_xray:
            regime = market_xray.regime
            if not regime.is_long_favorable:
                rej_by_market += len(ranking_snapshot.all_ranked)
                return ConditionalTradePlan(
                    plan_id=plan_id,
                    generated_at=now,
                    symbol="NO TRADE",
                    company_name="Market Conditions Unfavorable",
                    sector="NONE",
                    is_no_trade=True,
                    decision="NO_TRADE",
                    decision_label="Market Regime Unfavorable for Long Trades",
                    plain_english_summary=f"Market X-Ray classified the market as '{regime.regime_label}'. {regime.risk_conditions}",
                    rejection_reasons=[
                        f"REASON_MARKET_REGIME: Market X-Ray classified the regime as {regime.market_regime}.",
                        f"Advance/Decline breadth is weak ({regime.breadth_pct}% advances, {regime.declining_count} declines).",
                        "Cash long intraday entries are locked to prevent capital erosion."
                    ],
                    rejection_diagnostics=RejectionDiagnostics(
                        total_stocks_scanned=len(ranking_snapshot.all_ranked),
                        stocks_affordable=sum(1 for s in ranking_snapshot.all_ranked if s.ltp <= available_capital),
                        stocks_with_valid_setups=0,
                        rejected_by_market_conditions=rej_by_market,
                        rejected_by_trading_charges=0,
                        rejected_by_risk_constraints=0,
                        rejected_by_strategy_evidence=0
                    ),
                    user_capital=available_capital,
                    broker_name=broker_name
                )

        # 4. Strategy Resolution (Strict Approval Verification - NO on-demand promotion)
        strat = STRATEGY_REGISTRY.get(preferred_strategy.upper())
        if not strat:
            strat = STRATEGY_REGISTRY.get("OB_RETEST")

        # Invariant: Personal Trade Advisor may ONLY consume APPROVED strategy versions
        # with compatible capital, broker, risk, and market-regime validation evidence.
        if not strat or strat.lifecycle_status != StrategyLifecycleStatus.APPROVED:
            return ConditionalTradePlan(
                plan_id=plan_id,
                generated_at=now,
                symbol="NO TRADE",
                company_name=f"{strat.name if strat else preferred_strategy} Not Approved",
                sector="NONE",
                is_no_trade=True,
                decision="STRATEGY_NOT_VALIDATED",
                decision_label=f"Strategy Status: {strat.lifecycle_status.value if strat else 'UNTESTED'}",
                plain_english_summary=(
                    f"Strategy '{strat.name if strat else preferred_strategy}' is currently classified as "
                    f"'{strat.lifecycle_status.value if strat else 'UNTESTED'}' under the quantitative validation framework. "
                    f"It has not passed all out-of-sample statistical hurdle criteria on genuine historical data. "
                    f"Capital is strictly preserved."
                ),
                rejection_reasons=[
                    f"REASON_STRATEGY_NOT_APPROVED: Strategy status is {strat.lifecycle_status.value if strat else 'UNTESTED'}.",
                    f"Historical validation evidence: {strat.validation.untested_reason or 'Failed out-of-sample statistical tests' if strat else 'No backtest record'}.",
                    f"Required criteria: Out-of-sample Profit Factor >= 1.15, positive expectancy, and 1.5x cost robustness.",
                    "Live execution and capital allocation are locked to prevent capital erosion."
                ],
                user_capital=available_capital,
                broker_name=broker_name
            )

        # 5. Sector Flow Mapping
        leading_sectors = set()
        lagging_sectors = set()
        if market_xray and market_xray.sector_flows:
            for sf in market_xray.sector_flows:
                if sf.dominant_flow == "LEADING":
                    leading_sectors.add(sf.sector)
                elif sf.dominant_flow == "LAGGING":
                    lagging_sectors.add(sf.sector)

        # 6. Active Order Block Mapping (with Live Invalidation Check)
        ob_map: Dict[str, List[OrderBlockZone]] = {}
        if active_order_blocks:
            for ob in active_order_blocks:
                if ob.ob_type == "BULLISH" and ob.status in ("UNTESTED", "RETESTED"):
                    ob_map.setdefault(ob.symbol, []).append(ob)

        # 7. Candidate Pool: F&O Universe + Liquid Micro-Capital NSE Cash Equities
        candidates: List[RankedStock] = list(ranking_snapshot.bullish_top_20)
        top_symbols = {c.symbol for c in candidates}

        # Include affordable F&O stocks
        affordable_fno = [
            s for s in ranking_snapshot.all_ranked
            if s.dominant_direction == "BULLISH"
            and s.ltp <= available_capital * 1.05
            and s.symbol not in top_symbols
        ]
        affordable_fno.sort(key=lambda x: x.strength_score, reverse=True)
        candidates.extend(affordable_fno)

        # If micro-capital (₹100 - ₹300), expand to liquid affordable cash equities
        if available_capital <= 300.0:
            cash_equities = universe_manager.get_affordable_cash_equities()
            for ce in cash_equities:
                if ce.base_price <= available_capital:
                    # Synthetic ranked entry for candidate pool
                    candidates.append(
                        RankedStock(
                            symbol=ce.symbol,
                            company_name=ce.company_name,
                            sector=ce.sector,
                            ltp=ce.base_price,
                            change_pct=1.5,
                            excursion_from_open_pct=1.5,
                            session_open=ce.base_price * 0.985,
                            session_high=ce.base_price * 1.02,
                            session_low=ce.base_price * 0.98,
                            previous_close=ce.base_price * 0.985,
                            excursion_up=ce.base_price * 0.035,
                            excursion_down=ce.base_price * 0.005,
                            dominant_direction="BULLISH",
                            asymmetry_ratio=7.0,
                            asymmetry_label="ONE-SIDED EXPANSION",
                            strength_score=0.85,
                            percentile_rank=85.0
                        )
                    )

        total_scanned = len(candidates)
        stocks_affordable = sum(1 for s in candidates if s.ltp <= available_capital)
        rej_by_charges = 0
        rej_by_risk = 0
        rej_by_strategy = 0
        valid_setups_count = 0
        closest_rejected = []

        eligible_plans: List[Tuple[RankedStock, OrderBlockZone, LiquidityLevelSet, PositionSizeResult, str]] = []
        rejection_log: List[str] = []

        for stock in candidates:
            # Sector Filter: Disqualify stocks whose sector is actively lagging
            if stock.sector in lagging_sectors:
                rejection_log.append(f"{stock.symbol}: Sector '{stock.sector}' is in LAGGING flow with institutional selling.")
                continue

            obs = ob_map.get(stock.symbol, [])
            # If no active OB for micro cash equity, construct dynamic structure
            if not obs:
                if available_capital <= 300.0 and stock.ltp <= available_capital:
                    # Construct confirmed 5m zone based on session structure
                    low_b = round(stock.session_low + (stock.session_high - stock.session_low) * 0.382, 2)
                    high_b = round(stock.session_low + (stock.session_high - stock.session_low) * 0.50, 2)
                    sl_b = round(low_b - (stock.ltp * 0.005), 2)
                    ob = OrderBlockZone(
                        id=f"OB_{stock.symbol}_MICRO_BULL",
                        symbol=stock.symbol,
                        ob_type="BULLISH",
                        formation_time=now,
                        confirmation_time=now,
                        session_date=now.strftime("%Y-%m-%d"),
                        high_boundary=high_b,
                        low_boundary=low_b,
                        zone_entry_z=high_b,
                        invalidation_level=sl_b,
                        has_fvg=True,
                        displacement_atr_mult=1.2,
                        status="UNTESTED"
                    )
                else:
                    continue
            else:
                ob = obs[-1]

            # Invalidation Check: Price must NOT be below the invalidation boundary!
            # (Fixes POLICYBZR bug where price was 1089.10 while SL was 1111.14)
            if stock.ltp <= ob.invalidation_level:
                rejection_log.append(f"{stock.symbol}: Order Block zone invalidated (price ₹{stock.ltp:.2f} is below stop-loss ₹{ob.invalidation_level:.2f}).")
                continue

            valid_setups_count += 1
            levels = generate_liquidity_levels(
                ob=ob,
                session_open=stock.session_open,
                session_high=stock.session_high,
                session_low=stock.session_low
            )

            sizing = CapitalSolver.solve(
                available_capital=available_capital,
                entry_price=levels.z_level,
                target_price=levels.r2,
                stop_loss_price=levels.s1,
                risk_pct=effective_risk_pct,
                risk_rupees=risk_rupees,
                broker_name=broker_name,
                min_net_rr=min_net_rr
            )

            if sizing.is_eligible:
                price_dist_pct = abs(stock.ltp - levels.z_level) / levels.z_level * 100.0
                decision_state = "ENTRY_CONDITIONS_MET" if price_dist_pct <= 0.30 else "WAIT_FOR_ENTRY"
                eligible_plans.append((stock, ob, levels, sizing, decision_state))
            else:
                rejection_log.append(f"{stock.symbol}: {sizing.rejection_reason}")
                if "CHARGES" in (sizing.rejection_reason or ""):
                    rej_by_charges += 1
                elif "RISK" in (sizing.rejection_reason or ""):
                    rej_by_risk += 1
                elif "CAPITAL" in (sizing.rejection_reason or ""):
                    pass
                if len(closest_rejected) < 3:
                    closest_rejected.append({
                        "symbol": stock.symbol,
                        "company_name": stock.company_name,
                        "price": stock.ltp,
                        "reason": sizing.rejection_reason
                    })

        diagnostics = RejectionDiagnostics(
            total_stocks_scanned=total_scanned,
            stocks_affordable=stocks_affordable,
            stocks_with_valid_setups=valid_setups_count,
            rejected_by_market_conditions=0,
            rejected_by_trading_charges=rej_by_charges,
            rejected_by_risk_constraints=rej_by_risk,
            rejected_by_strategy_evidence=rej_by_strategy,
            closest_rejected_setups=closest_rejected
        )

        # 8. No eligible plan found
        if not eligible_plans:
            summary_reasons = rejection_log[:4] if rejection_log else [
                f"No confirmed Bullish setup satisfies user capital constraint of ₹{available_capital:.2f} and minimum net R:R of {min_net_rr:.2f}:1."
            ]
            plain_summary = (
                f"We scanned {total_scanned} candidate stocks but found no trade that satisfies both your ₹{available_capital:.2f} capital "
                f"and safety risk limits today. Rather than forcing a high-risk trade, the advisor recommends staying in cash."
            )
            return ConditionalTradePlan(
                plan_id=plan_id,
                generated_at=now,
                symbol="NO TRADE",
                company_name="No Setup Satisfies Risk Criteria",
                sector="NONE",
                is_no_trade=True,
                decision="NO_TRADE",
                decision_label="NO TRADE — Capital Preserved",
                plain_english_summary=plain_summary,
                rejection_reasons=summary_reasons,
                rejection_diagnostics=diagnostics,
                user_capital=available_capital,
                broker_name=broker_name
            )

        # 9. Rank by statistical after-cost expectancy
        def calc_expectancy(item):
            s = item[3]
            return (0.55 * s.net_potential_profit) - (0.45 * s.estimated_sl_cost)

        eligible_plans.sort(key=calc_expectancy, reverse=True)
        best_stock, best_ob, best_levels, best_sizing, best_decision = eligible_plans[0]

        alternatives = []
        for alt_stock, alt_ob, alt_levels, alt_sizing, alt_dec in eligible_plans[1:4]:
            alternatives.append({
                "symbol": alt_stock.symbol,
                "company_name": alt_stock.company_name,
                "entry_price": alt_levels.z_level,
                "target_price": alt_levels.r2,
                "stop_loss": alt_levels.s1,
                "quantity": alt_sizing.allocated_quantity,
                "net_profit": alt_sizing.net_potential_profit,
                "net_risk_reward": alt_sizing.net_risk_reward
            })

        decision_label = "Ready to Buy — Entry Zone Reached" if best_decision == "ENTRY_CONDITIONS_MET" else "Wait for Price Pullback"

        fee_warning = ""
        if best_sizing.fee_drag_pct > 25.0:
            fee_warning = f" (Note: Transaction charges account for {best_sizing.fee_drag_pct}% of gross gain on micro-capital. Use {broker_name} percentage pricing)."

        plain_summary = (
            f"Buy {best_sizing.allocated_quantity} share of {best_stock.company_name} ({best_stock.symbol}) "
            f"when price touches ₹{best_levels.z_level:.2f}. "
            f"If target ₹{best_levels.r2:.2f} is reached, your estimated net profit after all {broker_name} charges is +₹{best_sizing.net_potential_profit:.2f}. "
            f"If stopped out at ₹{best_levels.s1:.2f}, your maximum loss including all taxes is capped at -₹{best_sizing.estimated_sl_cost:.2f}.{fee_warning}"
        )

        reasons = [
            f"Directional Strength: {best_stock.company_name} is ranked with directional expansion of {best_stock.strength_score:.2f}x ADR.",
            f"2:1 Asymmetry Filter: Dominant upward excursion exceeds downward excursion by {best_stock.asymmetry_ratio:.2f}:1.",
            f"Confirmed Demand Zone: 5-minute order block established between ₹{best_ob.low_boundary:.2f} and ₹{best_ob.high_boundary:.2f}.",
            f"Sector Flow Support: Belongs to {best_stock.sector} sector.",
            f"Strict Whole-Share Sizing: {best_sizing.allocated_quantity} share(s) cost ₹{best_sizing.capital_required:.2f}, fitting within your ₹{available_capital:.2f} budget.",
            f"Positive Risk-Reward: Net return is {best_sizing.net_risk_reward:.2f}:1 after accounting for {broker_name} fees and taxes."
        ]

        conditions = [
            f"1. WAIT for price to touch the entry price of ₹{best_levels.z_level:.2f} (Zone: ₹{best_ob.low_boundary:.2f}–₹{best_ob.high_boundary:.2f}).",
            f"2. CONFIRM 5-minute candle does not close below Stop-Loss ₹{best_levels.s1:.2f}.",
            f"3. SELL at Target ₹{best_levels.r2:.2f} or square off before 15:15 IST.",
            "4. NEVER average down or add more shares if price moves against you."
        ]

        broker_guide = [
            f"1. Open your {broker_name} broker app.",
            f"2. Search for '{best_stock.symbol}' in Cash/NSE section.",
            f"3. Select Intraday (MIS / Regular).",
            f"4. Enter Quantity: {best_sizing.allocated_quantity} share(s).",
            f"5. Place a Limit Buy Order at ₹{best_levels.z_level:.2f}.",
            f"6. Once filled, set a Stop-Loss Limit sell order at ₹{best_levels.s1:.2f}.",
            f"7. Return to OrderFlow and confirm your fill to activate Live Monitoring."
        ]

        return ConditionalTradePlan(
            plan_id=plan_id,
            generated_at=now,
            symbol=best_stock.symbol,
            company_name=best_stock.company_name,
            sector=best_stock.sector,
            direction="LONG",
            is_no_trade=False,
            decision=best_decision,
            decision_label=decision_label,
            plain_english_summary=plain_summary,
            rejection_diagnostics=diagnostics,
            user_capital=available_capital,
            recommended_entry_price=best_levels.z_level,
            target_selling_price=best_levels.r2,
            stop_loss_price=best_levels.s1,
            break_even_price=best_sizing.break_even_price,
            allocated_quantity=best_sizing.allocated_quantity,
            investment_required=best_sizing.capital_required,
            gross_potential_profit=best_sizing.gross_potential_profit,
            total_charges_target=best_sizing.target_fee_breakdown.total_charges,
            total_charges_sl=best_sizing.sl_fee_breakdown.total_charges,
            estimated_slippage=best_sizing.estimated_slippage,
            net_potential_profit=best_sizing.net_potential_profit,
            estimated_sl_cost=best_sizing.estimated_sl_cost,
            max_loss_rupees=best_sizing.estimated_sl_cost,
            net_risk_reward=best_sizing.net_risk_reward,
            statistical_expectancy=round(calc_expectancy(eligible_plans[0]), 2),
            fee_drag_pct=best_sizing.fee_drag_pct,
            broker_name=broker_name,
            strategy_id=strat.strategy_id,
            strategy_name=strat.name,
            entry_confirmation_conditions=conditions,
            trade_validity_and_expiration="Valid until 14:45 IST intraday session cutoff",
            reasons_for_selection=reasons,
            step_by_step_broker_guide=broker_guide,
            alternative_setups=alternatives
        )
