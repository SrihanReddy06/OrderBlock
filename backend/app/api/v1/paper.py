from fastapi import APIRouter
from pydantic import BaseModel
from typing import Dict, List
import datetime

router = APIRouter(prefix="/paper", tags=["Paper Trading"])

# In-memory paper trading ledger
PAPER_ACCOUNTS = {
    "SIM_1000": {"account_id": "SIM_1000", "initial": 1000.0, "balance": 1000.0},
    "SIM_5000": {"account_id": "SIM_5000", "initial": 5000.0, "balance": 5000.0},
    "SIM_10000": {"account_id": "SIM_10000", "initial": 10000.0, "balance": 10000.0},
}
PAPER_TRADES: List[Dict] = []


class PaperOrderRequest(BaseModel):
    account_id: str
    symbol: str
    direction: str  # 'LONG'
    quantity: int
    entry_price: float
    target_price: float
    stop_loss_price: float


@router.get("/accounts")
async def get_accounts():
    return {"accounts": list(PAPER_ACCOUNTS.values())}


@router.post("/execute")
async def execute_paper_order(req: PaperOrderRequest):
    acc = PAPER_ACCOUNTS.get(req.account_id)
    if not acc:
        acc = {"account_id": req.account_id, "initial": 1000.0, "balance": 1000.0}
        PAPER_ACCOUNTS[req.account_id] = acc

    required_funds = req.quantity * req.entry_price
    if required_funds > acc["balance"]:
        return {"status": "rejected", "reason": "Insufficient paper balance."}

    acc["balance"] -= required_funds
    trade_id = f"PTRD_{req.symbol}_{len(PAPER_TRADES)+1}"
    record = {
        "trade_id": trade_id,
        "account_id": req.account_id,
        "symbol": req.symbol,
        "direction": req.direction,
        "quantity": req.quantity,
        "entry_price": req.entry_price,
        "target_price": req.target_price,
        "stop_loss_price": req.stop_loss_price,
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "status": "ACTIVE"
    }
    PAPER_TRADES.append(record)

    return {
        "status": "success",
        "trade": record,
        "new_balance": round(acc["balance"], 2)
    }


@router.get("/history")
async def get_paper_history():
    return {"trades": PAPER_TRADES}
