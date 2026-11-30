import os
import json
import datetime
import logging
import asyncio
from fastapi import APIRouter
from typing import Dict, List, Optional
from pydantic import BaseModel
from sqlalchemy import select

from backend.app.db.session import AsyncSessionLocal
from backend.app.db.models import Trade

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
                content = f.read().strip()
                if content:
                    return json.loads(content)
        except Exception as e:
            logger.error(f"Failed to read journal file: {e}")
    # An empty trading journal must remain empty. Do not load fake trades.
    return []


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


async def persist_trade_to_db(rec: Dict) -> bool:
    """Commits trade to relational database with ACID transaction rollback/commit guarantees"""
    try:
        async with AsyncSessionLocal() as session:
            async with session.begin():
                stmt = select(Trade).where(Trade.id == rec["trade_id"])
                res = await session.execute(stmt)
                existing = res.scalar_one_or_none()
                if existing:
                    logger.warning(f"Trade {rec['trade_id']} already exists in database transaction.")
                    return False

                trade_obj = Trade(
                    id=rec["trade_id"],
                    symbol=rec["symbol"],
                    trade_type=rec["environment"],
                    direction=rec["direction"],
                    status="COMPLETED",
                    quantity=rec["quantity"],
                    planned_entry=rec["planned_entry"],
                    actual_entry=rec["actual_entry"],
                    planned_target=rec.get("target_price", rec["actual_entry"] * 1.01),
                    planned_stop_loss=rec.get("stop_loss", rec["actual_entry"] * 0.99),
                    actual_exit=rec["actual_exit"],
                    entry_time=datetime.datetime.now(datetime.timezone.utc),
                    exit_time=datetime.datetime.now(datetime.timezone.utc),
                    gross_pnl=rec["gross_pnl"],
                    brokerage_and_taxes=rec["brokerage_and_taxes"],
                    net_pnl=rec["net_pnl"],
                    exit_reason=rec["exit_reason"],
                    notes=rec.get("notes", "")
                )
                session.add(trade_obj)
            # Transaction commits automatically at exit of session.begin()
            logger.info(f"Committed trade {rec['trade_id']} to database transaction successfully.")
            return True
    except Exception as e:
        logger.error(f"Database transaction failed for trade {rec.get('trade_id')}: {e}")
        return False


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

    # Trigger asynchronous database transaction persistence if event loop is running
    try:
        loop = asyncio.get_event_loop()
        if loop.is_running():
            asyncio.create_task(persist_trade_to_db(rec))
        else:
            loop.run_until_complete(persist_trade_to_db(rec))
    except Exception as e:
        logger.debug(f"Async DB transaction scheduled via background thread or deferred: {e}")

    logger.info(f"Recorded trade {trade_id} ({symbol}) to persistent journal ledger ({environment}).")


@router.get("/trades", response_model=List[JournalTradeRecord])
async def get_journal_trades(environment: Optional[str] = "LIVE"):
    """Returns persistent recorded journal trades filtered by environment with database transaction fallback"""
    if environment == "TEST_QUARANTINE":
        return _load_quarantine()

    # Attempt to load from database first with transaction isolation
    db_records: List[JournalTradeRecord] = []
    try:
        async with AsyncSessionLocal() as session:
            stmt = select(Trade)
            if environment and environment != "ALL":
                stmt = stmt.where(Trade.trade_type == environment)
            res = await session.execute(stmt)
            trades = res.scalars().all()
            for t in trades:
                db_records.append(JournalTradeRecord(
                    trade_id=t.id,
                    date=t.entry_time.strftime("%Y-%m-%d") if t.entry_time else datetime.date.today().strftime("%Y-%m-%d"),
                    symbol=t.symbol,
                    strategy_id="OB_RETEST",
                    market_regime="BULLISH_TREND",
                    sector="GENERAL",
                    direction=t.direction,
                    quantity=t.quantity,
                    planned_entry=float(t.planned_entry),
                    actual_entry=float(t.actual_entry or t.planned_entry),
                    actual_exit=float(t.actual_exit or t.planned_target),
                    gross_pnl=float(t.gross_pnl),
                    brokerage_and_taxes=float(t.brokerage_and_taxes),
                    net_pnl=float(t.net_pnl),
                    exit_reason=t.exit_reason or "COMPLETED",
                    environment=t.trade_type,
                    notes=t.notes or ""
                ))
    except Exception as e:
        logger.warning(f"Database query failed, falling back to disk journal: {e}")

    if db_records:
        return db_records

    all_recs = _load_journal()
    if environment == "ALL" or not environment:
        return all_recs
    else:
        return [r for r in all_recs if r.get("environment") == environment]


@router.get("/stats", response_model=JournalStatsResponse)
async def get_journal_stats(environment: Optional[str] = "LIVE"):
    """Calculates performance intelligence, fee drag, and regime insights strictly for selected environment"""
    if environment == "TEST_QUARANTINE":
        records = _load_quarantine()
    elif environment == "ALL" or not environment:
        records = _load_journal()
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
