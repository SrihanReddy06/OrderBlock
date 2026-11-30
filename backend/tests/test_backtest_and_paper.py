import pytest
import datetime
from httpx import AsyncClient, ASGITransport
from backend.app.main import app
from backend.app.services.trading.monitor import trade_monitor


@pytest.mark.asyncio
async def test_paper_trading_execution_and_balance():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        # 1. Fetch initial paper accounts
        acc_res = await ac.get("/api/v1/paper/accounts")
        assert acc_res.status_code == 200
        accounts = acc_res.json()["accounts"]
        sim_1000 = next(a for a in accounts if a["account_id"] == "SIM_1000")
        initial_balance = sim_1000["balance"]

        # 2. Execute paper trade: Buy 1 share @ ₹450
        order_payload = {
            "account_id": "SIM_1000",
            "symbol": "TATAPOWER",
            "direction": "LONG",
            "quantity": 1,
            "entry_price": 450.0,
            "target_price": 470.0,
            "stop_loss_price": 442.0
        }
        exec_res = await ac.post("/api/v1/paper/execute", json=order_payload)
        assert exec_res.status_code == 200
        data = exec_res.json()
        assert data["status"] == "success"
        assert data["new_balance"] == initial_balance - 450.0

        # 3. Check history
        hist_res = await ac.get("/api/v1/paper/history")
        assert hist_res.status_code == 200
        history = hist_res.json()["trades"]
        assert len(history) > 0
        assert history[-1]["symbol"] == "TATAPOWER"


@pytest.mark.asyncio
async def test_backtest_execution():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        bt_payload = {
            "capital": 1000.0,
            "start_date": "2026-10-01",
            "end_date": "2026-11-24",
            "min_net_rr": 1.5,
            "broker": "GROWW"
        }
        res = await ac.post("/api/v1/backtest/run", json=bt_payload)
        assert res.status_code == 200
        data = res.json()
        assert data["total_trades"] > 0
        assert data["win_rate_pct"] >= 0.0
        assert data["total_charges_and_slippage"] >= 0.0
        assert data["profit_factor"] >= 0.0


@pytest.mark.asyncio
async def test_live_monitor_lifecycle(tmp_path):
    from backend.app.services.trading.monitor import TradeLifecycleMonitor
    test_storage = str(tmp_path / "lifecycle_monitor.json")
    monitor = TradeLifecycleMonitor(storage_path=test_storage)

    # 1. Start trade monitoring in isolated test environment
    trade = monitor.start_monitoring_plan(
        plan_id=f"TEST_PLAN_{datetime.datetime.now().strftime('%H%M%S')}",
        symbol="HDFCBANK",
        entry_price=1720.0,
        target_price=1745.0,
        stop_loss_price=1710.0,
        quantity=1,
        capital=1000.0,
        environment="TEST"
    )
    assert trade.status == "WAITING_FOR_ENTRY"

    # 2. Simulate price tick triggering entry
    monitor.process_tick("HDFCBANK", 1720.5)
    assert trade.status == "ENTRY_CONFIRMED"

    # 3. Record manual execution
    monitor.record_manual_entry(trade.trade_id, 1720.5)
    assert trade.status == "ACTIVE_TRADE"

    # 4. Simulate price hitting target -> Triggers TARGET_ALERT (no auto execution of real capital)
    monitor.process_tick("HDFCBANK", 1746.0)
    assert trade.status == "TARGET_ALERT"

    # 5. User confirms exit
    exit_t = monitor.record_manual_exit(trade.trade_id, 1746.0, reason="TARGET_REACHED")
    assert exit_t.status == "COMPLETED"
    assert exit_t.gross_pnl > 0.0
    assert exit_t.net_pnl > 0.0
