import os
import json
import datetime
import logging
from fastapi import APIRouter
from typing import Dict, List, Optional
from pydantic import BaseModel

logger = logging.getLogger("orderflow.journal")
router = APIRouter(prefix="/journal", tags=["Trading Journal & Performance Intelligence"])

JOURNAL_FILE = os.path.join(os.path.dirname(__file__), "..", "..", "..", "data", "trading_journal.json")
QUARANTINE_FILE = os.path.join(os.path.dirname(__file__), "..", "..", "..", "data", "quarantined_test_trades.json")


class JournalTradeRecord(BaseModel):
    trade_id: str
    date: str
    symbol: str
    strategy_id: str = "OB_RETEST"
    market_regime: str = "BULLISH_TREND"
    sector: str = "GENERAL"
    direction: str = "LONG"
    quantity: int
    planned_entry: float
    actual_entry: float
    actual_exit: float
    gross_pnl: float
    brokerage_and_taxes: float
    net_pnl: float
    exit_reason: str  # 'TARGET_REACHED', 'STOP_LOSS_REACHED', 'MANUAL_EXIT', 'TIME_SQUARE_OFF'
    environment: str = "LIVE"  # 'LIVE', 'PAPER', 'HISTORICAL_SAMPLE', 'TEST_QUARANTINE'
    notes: str = ""


class RegimePerformanceStat(BaseModel):
    regime: str
    trades_count: int
    win_rate_pct: float
    net_pnl: float


class StrategyPerformanceStat(BaseModel):
    strategy_id: str
    trades_count: int
    win_rate_pct: float
    net_pnl: float


class JournalStatsResponse(BaseModel):
    total_trades: int
    win_count: int
    loss_count: int
    win_rate_pct: float
    total_gross_pnl: float
    total_fees_and_taxes: float
    total_net_pnl: float
    fee_drag_pct: float  # Percentage of gross profit eroded by fees
    profit_factor: float
    average_win_net: float
    average_loss_net: float
    performance_by_regime: List[RegimePerformanceStat]
    performance_by_strategy: List[StrategyPerformanceStat]
    plain_english_insights: List[str]


def _load_journal() -> List[Dict]:
    if os.path.exists(JOURNAL_FILE):
        try:
            with open(JOURNAL_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Failed to read journal file: {e}")

    # Initial seed trades representing realistic executed trades
    initial_seed = [
        {
            "trade_id": "JRNL_001",
            "date": "2026-11-18",
            "symbol": "TCS",
            "strategy_id": "OB_RETEST",
            "market_regime": "BULLISH_TREND",
            "sector": "IT",
            "direction": "LONG",
            "quantity": 1,
            "planned_entry": 2420.00,
            "actual_entry": 2420.50,
            "actual_exit": 2485.00,
            "gross_pnl": 64.50,
            "brokerage_and_taxes": 7.80,
            "net_pnl": 56.70,
            "exit_reason": "TARGET_REACHED",
            "notes": "Disciplined entry at 5m order block. IT sector was leading at +1.8%."
        },
        {
            "trade_id": "JRNL_002",
            "date": "2026-11-20",
            "symbol": "DABUR",
            "strategy_id": "OB_RETEST",
            "market_regime": "BULLISH_TREND",
            "sector": "FMCG",
            "direction": "LONG",
            "quantity": 2,
            "planned_entry": 394.00,
            "actual_entry": 394.20,
            "actual_exit": 403.00,
            "gross_pnl": 17.60,
            "brokerage_and_taxes": 4.10,
            "net_pnl": 13.50,
            "exit_reason": "TARGET_REACHED",
            "notes": "Affordable FMCG setup for small capital. Held smoothly to target."
        },
        {
            "trade_id": "JRNL_003",
            "date": "2026-11-21",
            "symbol": "TATAMOTORS",
            "strategy_id": "SECTOR_MOMENTUM",
            "market_regime": "RANGE_BOUND",
            "sector": "AUTO",
            "direction": "LONG",
            "quantity": 1,
            "planned_entry": 780.00,
            "actual_entry": 780.00,
            "actual_exit": 768.00,
            "gross_pnl": -12.00,
            "brokerage_and_taxes": 3.40,
            "net_pnl": -15.40,
            "exit_reason": "STOP_LOSS_REACHED",
            "notes": "Strict stop-loss respected at S1 invalidation. Avoided holding into close."
        },
        {
            "trade_id": "JRNL_004",
            "date": "2026-11-24",
            "symbol": "PERSISTENT",
            "strategy_id": "MOMENTUM_CONTINUATION",
            "market_regime": "BULLISH_TREND",
            "sector": "IT",
            "direction": "LONG",
            "quantity": 1,
            "planned_entry": 6160.00,
            "actual_entry": 6162.00,
            "actual_exit": 6280.00,
            "gross_pnl": 118.00,
            "brokerage_and_taxes": 14.20,
            "net_pnl": 103.80,
            "exit_reason": "TARGET_REACHED",
            "notes": "One-sided expansion flag breakout in leading IT sector."
        }
    ]
    _save_journal(initial_seed)
    return initial_seed


def _save_journal(records: List[Dict]):
    try:
        os.makedirs(os.path.dirname(JOURNAL_FILE), exist_ok=True)
        with open(JOURNAL_FILE, "w", encoding="utf-8") as f:
            json.dump(records, f, indent=2)
    except Exception as e:
        logger.error(f"Failed to write journal file: {e}")


def _load_quarantine() -> List[Dict]:
    if os.path.exists(QUARANTINE_FILE):
        try:
            with open(QUARANTINE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Failed to read quarantine file: {e}")
    return []


def record_trade_to_journal(
    trade_id: str,
    symbol: str,
    strategy_id: str,
    market_regime: str,
    sector: str,
    quantity: int,
    planned_entry: float,
    actual_entry: float,
    actual_exit: float,
    gross_pnl: float,
    brokerage_and_taxes: float,
    net_pnl: float,
    exit_reason: str,
    environment: str = "LIVE",
    notes: str = ""
):
    # Strict quarantine: Automated test records must NEVER be appended to real user journals
    if environment == "TEST" or symbol.startswith("TEST") or "TEST" in trade_id:
        logger.info(f"Test trade {trade_id} excluded from live journal persistence.")
        return

    records = _load_journal()
    # Check if duplicate trade_id exists
    if any(r.get("trade_id") == trade_id for r in records):
        logger.warning(f"Trade {trade_id} already exists in journal.")
        return

    rec = {
        "trade_id": trade_id,
        "date": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d"),
        "symbol": symbol,
        "strategy_id": strategy_id,
        "market_regime": market_regime,
        "sector": sector,
        "direction": "LONG",
        "quantity": quantity,
        "planned_entry": planned_entry,
        "actual_entry": actual_entry,
        "actual_exit": actual_exit,
        "gross_pnl": gross_pnl,
        "brokerage_and_taxes": brokerage_and_taxes,
        "net_pnl": net_pnl,
        "exit_reason": exit_reason,
        "environment": environment,
        "notes": notes
    }
    records.append(rec)
    _save_journal(records)
    logger.info(f"Recorded trade {trade_id} ({symbol}) to persistent journal ledger ({environment}).")


@router.get("/trades", response_model=List[JournalTradeRecord])
async def get_journal_trades(environment: Optional[str] = "LIVE"):
    """Returns persistent recorded journal trades filtered by environment"""
    if environment == "TEST_QUARANTINE":
        return _load_quarantine()

    all_recs = _load_journal()
    if environment == "ALL" or not environment:
        return all_recs
    elif environment == "LIVE":
        return [r for r in all_recs if r.get("environment") in ("LIVE", "HISTORICAL_SAMPLE")]
    else:
        return [r for r in all_recs if r.get("environment") == environment]


@router.get("/stats", response_model=JournalStatsResponse)
async def get_journal_stats(environment: Optional[str] = "LIVE"):
    """Calculates performance intelligence, fee drag, and regime insights strictly for selected environment"""
    if environment == "TEST_QUARANTINE":
        records = _load_quarantine()
    elif environment == "ALL" or not environment:
        records = _load_journal()
    elif environment == "LIVE":
        records = [r for r in _load_journal() if r.get("environment") in ("LIVE", "HISTORICAL_SAMPLE")]
    else:
        records = [r for r in _load_journal() if r.get("environment") == environment]

    tot_trades = len(records)
    if tot_trades == 0:
        return JournalStatsResponse(
            total_trades=0,
            win_count=0,
            loss_count=0,
            win_rate_pct=0.0,
            total_gross_pnl=0.0,
            total_fees_and_taxes=0.0,
            total_net_pnl=0.0,
            fee_drag_pct=0.0,
            profit_factor=0.0,
            average_win_net=0.0,
            average_loss_net=0.0,
            performance_by_regime=[],
            performance_by_strategy=[],
            plain_english_insights=[
                f"No confirmed trades found in '{environment}' environment.",
                "Performance metrics and fee drag analytics will populate when positions are confirmed and closed."
            ]
        )

    wins = [t for t in records if t["net_pnl"] > 0]
    losses = [t for t in records if t["net_pnl"] <= 0]

    win_rate = round((len(wins) / tot_trades) * 100.0, 1)
    tot_gross = round(sum(t["gross_pnl"] for t in records), 2)
    tot_fees = round(sum(t["brokerage_and_taxes"] for t in records), 2)
    tot_net = round(sum(t["net_pnl"] for t in records), 2)

    fee_drag = round((tot_fees / max(1.0, tot_gross)) * 100.0, 1) if tot_gross > 0 else 0.0

    gp = sum(t["gross_pnl"] for t in wins)
    gl = abs(sum(t["gross_pnl"] for t in losses))
    profit_factor = round(gp / max(1.0, gl + tot_fees), 2)

    avg_win = round(sum(t["net_pnl"] for t in wins) / max(1, len(wins)), 2)
    avg_loss = round(abs(sum(t["net_pnl"] for t in losses)) / max(1, len(losses)), 2)

    # Regime breakdown
    regime_map: Dict[str, List[Dict]] = {}
    for r in records:
        regime_map.setdefault(r.get("market_regime", "BULLISH_TREND"), []).append(r)

    reg_stats: List[RegimePerformanceStat] = []
    for reg, reg_list in regime_map.items():
        r_wins = [t for t in reg_list if t["net_pnl"] > 0]
        r_wr = round((len(r_wins) / len(reg_list)) * 100.0, 1)
        r_net = round(sum(t["net_pnl"] for t in reg_list), 2)
        reg_stats.append(RegimePerformanceStat(regime=reg, trades_count=len(reg_list), win_rate_pct=r_wr, net_pnl=r_net))

    # Strategy breakdown
    strat_map: Dict[str, List[Dict]] = {}
    for r in records:
        strat_map.setdefault(r.get("strategy_id", "OB_RETEST"), []).append(r)

    strat_stats: List[StrategyPerformanceStat] = []
    for st, st_list in strat_map.items():
        s_wins = [t for t in st_list if t["net_pnl"] > 0]
        s_wr = round((len(s_wins) / len(st_list)) * 100.0, 1)
        s_net = round(sum(t["net_pnl"] for t in st_list), 2)
        strat_stats.append(StrategyPerformanceStat(strategy_id=st, trades_count=len(st_list), win_rate_pct=s_wr, net_pnl=s_net))

    # Plain English Insights
    insights = []
    if fee_drag >= 20.0:
        insights.append(f"Brokerage Drag Warning: Brokerage and statutory taxes consumed {fee_drag}% of gross profits. For small accounts under ₹1,000, prioritize setups with larger percentage targets (Target 2) to increase after-cost profit retention.")
    else:
        insights.append(f"Low Fee Drag: Transaction costs accounted for only {fee_drag}% of gross gains, preserving net capital efficiency.")

    bull_stat = next((s for s in reg_stats if s.regime == "BULLISH_TREND"), None)
    if bull_stat and bull_stat.win_rate_pct >= 60.0:
        insights.append(f"Market Regime Edge: Your win rate in BULLISH_TREND conditions is {bull_stat.win_rate_pct}%, generating +₹{bull_stat.net_pnl:.2f} net profit.")

    insights.append(f"Sample Size Note: Performance calculated across {tot_trades} confirmed trades in '{environment}' environment.")

    return JournalStatsResponse(
        total_trades=tot_trades,
        win_count=len(wins),
        loss_count=len(losses),
        win_rate_pct=win_rate,
        total_gross_pnl=tot_gross,
        total_fees_and_taxes=tot_fees,
        total_net_pnl=tot_net,
        fee_drag_pct=fee_drag,
        profit_factor=profit_factor,
        average_win_net=avg_win,
        average_loss_net=avg_loss,
        performance_by_regime=reg_stats,
        performance_by_strategy=strat_stats,
        plain_english_insights=insights
    )
