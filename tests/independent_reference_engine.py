import os
import math
from typing import Dict, List, Any, Optional

def compute_reference_atr(candles: List[Dict], period: int = 14) -> List[float]:
    """Independent reference calculation of 14-period ATR"""
    atrs = []
    tr_history = []
    for i, c in enumerate(candles):
        h, l, cl = c["high"], c["low"], c["close"]
        if i == 0:
            tr = h - l
        else:
            prev_cl = candles[i - 1]["close"]
            tr = max(h - l, abs(h - prev_cl), abs(l - prev_cl))
        tr_history.append(tr)
        if len(tr_history) < period:
            atrs.append(sum(tr_history) / len(tr_history))
        else:
            atrs.append(sum(tr_history[-period:]) / period)
    return atrs

class ReferenceBacktester:
    """
    Independent reference backtest implementation built from first principles
    with ZERO dependencies on EventDrivenBacktester or PortfolioManager.
    Used for Phase 4 execution verification and reconciliation.
    """

    def __init__(
        self,
        capital: float = 100000.0,
        risk_pct: float = 1.0,
        broker_name: str = "GROWW",
        tick_size: float = 0.05,
        slippage_multiplier: float = 1.0
    ):
        self.initial_capital = capital
        self.cash = capital
        self.risk_pct = risk_pct
        self.broker_name = broker_name
        self.tick_size = tick_size
        self.slippage_multiplier = slippage_multiplier

    def calculate_reference_charges(self, qty: int, price: float, is_buy: bool) -> float:
        """Independent statutory fee computation based on official SEBI/Groww rules"""
        turnover = qty * price
        # Brokerage: 0.1% or 20 max, capped at 2.5% turnover
        raw_brok = turnover * 0.001
        capped_brok = min(20.0, raw_brok)
        brok = round(min(capped_brok, turnover * 0.025), 2)
        
        # STT: 0.025% on sell only
        stt = round(turnover * 0.00025) if not is_buy else 0.0
        # Exchange: 0.00297% on both legs
        ex = round(turnover * 0.0000297, 2)
        # Stamp: 0.003% on buy only
        stamp = round(turnover * 0.00003, 2) if is_buy else 0.0
        # SEBI: 0.0001%
        sebi = round(turnover * 0.000001, 2)
        # IPFT: 0.0001%
        ipft = round(turnover * 0.000001, 2)
        # GST: 18% on (brok + ex + sebi + ipft)
        gst = round((brok + ex + sebi + ipft) * 0.18, 2)

        return round(brok + stt + ex + stamp + sebi + ipft + gst, 2)

    def run_reconciliation(self, candles_by_symbol: Dict[str, List[Dict]], strategy_id: str = "OB_RETEST") -> Dict[str, Any]:
        """
        Executes reference event loop and records all trade fills, exits, slippage, and charges.
        """
        # Collect all events chronologically
        events = []
        for sym, bars in candles_by_symbol.items():
            for b in bars:
                events.append({
                    "symbol": sym,
                    "timestamp": b.get("timestamp") or b.get("datetime_ist"),
                    "open": b["open"],
                    "high": b["high"],
                    "low": b["low"],
                    "close": b["close"],
                    "volume": b.get("volume", 0),
                    "is_session_close": b.get("is_session_close", False)
                })

        events.sort(key=lambda x: str(x["timestamp"]))

        trades = []
        open_pos = {}  # symbol -> position
        pending_orders = []

        for e in events:
            sym = e["symbol"]
            eff_tick = self.tick_size
            spread_ticks = 2 if e["open"] < 200.0 else 1
            slip_per_share = round(spread_ticks * eff_tick * self.slippage_multiplier, 2)

            # 1. Process pending entry orders for this symbol
            rem_orders = []
            for ord_item in pending_orders:
                if ord_item["symbol"] == sym:
                    entry_fill_price = round(e["open"] + slip_per_share, 2)
                    entry_fee = self.calculate_reference_charges(ord_item["qty"], entry_fill_price, is_buy=True)
                    tot_cost = round((ord_item["qty"] * entry_fill_price) + entry_fee, 2)
                    if tot_cost <= self.cash:
                        self.cash -= tot_cost
                        open_pos[sym] = {
                            "trade_id": ord_item["trade_id"],
                            "symbol": sym,
                            "qty": ord_item["qty"],
                            "entry_price": entry_fill_price,
                            "entry_time": str(e["timestamp"]),
                            "target_price": ord_item["target"],
                            "stop_loss_price": ord_item["stop_loss"],
                            "entry_fee": entry_fee,
                            "entry_slip": round(slip_per_share * ord_item["qty"], 2),
                            "holding_bars": 0,
                            "mfe": 0.0,
                            "mae": 0.0
                        }
                else:
                    rem_orders.append(ord_item)
            pending_orders = rem_orders

            # 2. Process open position exits for this symbol
            if sym in open_pos:
                pos = open_pos[sym]
                pos["holding_bars"] += 1
                cur_fav = max(0.0, round(e["high"] - pos["entry_price"], 2))
                cur_adv = max(0.0, round(pos["entry_price"] - e["low"], 2))
                pos["mfe"] = max(pos["mfe"], cur_fav)
                pos["mae"] = max(pos["mae"], cur_adv)

                hit_target = (e["high"] >= pos["target_price"] + eff_tick)
                hit_stop = (e["low"] <= pos["stop_loss_price"])

                exit_reason = None
                exit_price = 0.0

                if hit_target and hit_stop:
                    exit_reason = "CONSERVATIVE_CONFLICT_SL"
                    exit_price = round(pos["stop_loss_price"] - slip_per_share, 2)
                elif hit_stop:
                    exit_reason = "STOP_LOSS_HIT"
                    exit_price = round(pos["stop_loss_price"] - slip_per_share, 2)
                elif hit_target:
                    exit_reason = "TARGET_HIT"
                    exit_price = pos["target_price"]
                elif e["is_session_close"] or pos["holding_bars"] >= 40:
                    exit_reason = "TIME_SQUARE_OFF"
                    exit_price = round(e["close"] - slip_per_share, 2)

                if exit_reason:
                    exit_fee = self.calculate_reference_charges(pos["qty"], exit_price, is_buy=False)
                    exit_slip = round(slip_per_share * pos["qty"], 2) if exit_reason != "TARGET_HIT" else 0.0
                    gross_pnl = round((exit_price - pos["entry_price"]) * pos["qty"], 2)
                    tot_charges = round(pos["entry_fee"] + exit_fee, 2)
                    tot_slip = round(pos["entry_slip"] + exit_slip, 2)
                    net_pnl = round(gross_pnl - tot_charges, 2)

                    # Return capital to cash
                    gross_val = round(pos["qty"] * exit_price, 2)
                    self.cash = round(self.cash + gross_val - exit_fee, 2)

                    trades.append({
                        "trade_id": pos["trade_id"],
                        "symbol": sym,
                        "entry_price": pos["entry_price"],
                        "exit_price": exit_price,
                        "exit_reason": exit_reason,
                        "qty": pos["qty"],
                        "gross_pnl": gross_pnl,
                        "total_charges": tot_charges,
                        "total_slippage": tot_slip,
                        "net_pnl": net_pnl,
                        "holding_bars": pos["holding_bars"],
                        "mfe": pos["mfe"],
                        "mae": pos["mae"]
                    })
                    del open_pos[sym]

        return {
            "total_trades": len(trades),
            "final_cash": round(self.cash, 2),
            "net_pnl_sum": round(sum(t["net_pnl"] for t in trades), 2),
            "trades": trades
        }
