import pytest
from httpx import AsyncClient, ASGITransport
from backend.app.main import app


@pytest.mark.asyncio
async def test_api_health():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        res = await ac.get("/health")
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "healthy"
        assert data["app"] == "OrderFlow"


@pytest.mark.asyncio
async def test_api_universe_and_xray():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        # Test universe
        u_res = await ac.get("/api/v1/market/universe")
        assert u_res.status_code == 200
        u_data = u_res.json()
        assert u_data["count"] >= 50

        # Test market xray
        x_res = await ac.get("/api/v1/market/xray")
        assert x_res.status_code == 200
        x_data = x_res.json()
        assert x_data["total_universe"] >= 50
        assert len(x_data["sector_flows"]) > 0


@pytest.mark.asyncio
async def test_api_terminal_rankings():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        r_res = await ac.get("/api/v1/terminal/rankings")
        assert r_res.status_code == 200
        r_data = r_res.json()
        assert "bullish_top_20" in r_data
        assert "bearish_top_20" in r_data
        assert "bullish_picks" in r_data


@pytest.mark.asyncio
async def test_api_advisor_plan_1000_rupees():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        payload = {
            "capital": 1000.0,
            "risk_pct": 1.0,
            "min_net_rr": 1.5,
            "broker": "GROWW"
        }
        res = await ac.post("/api/v1/advisor/plan", json=payload)
        assert res.status_code == 200
        data = res.json()
        assert "plan_id" in data
        assert "is_no_trade" in data
        assert data["user_capital"] == 1000.0


@pytest.mark.asyncio
async def test_api_fee_calculator():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        payload = {
            "quantity": 10,
            "buy_price": 500.0,
            "sell_price": 515.0
        }
        res = await ac.post("/api/v1/advisor/calculate-fees", json=payload)
        assert res.status_code == 200
        data = res.json()
        assert data["total_charges"] > 0.0
        assert data["break_even_price"] >= 500.05


@pytest.mark.asyncio
async def test_api_telemetry():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        res = await ac.get("/api/v1/market/telemetry")
        assert res.status_code == 200
        data = res.json()
        assert "status_label" in data
        assert "is_recommendation_enabled" in data
        assert "market_coverage_pct" in data


@pytest.mark.asyncio
async def test_api_set_mode_and_live_sync():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        # Test switching to LIVE mode
        res_live = await ac.post("/api/v1/market/set-mode", json={"mode": "LIVE"})
        assert res_live.status_code == 200
        data_live = res_live.json()
        assert data_live["mode"] == "LIVE"

        # Check telemetry reflects LIVE mode
        res_telem = await ac.get("/api/v1/market/telemetry")
        assert res_telem.status_code == 200
        telem_data = res_telem.json()
        assert telem_data["active_mode"] == "LIVE"
        assert telem_data["status_label"] == "LIVE FEED"

        # Test switching back to SYNTHETIC_DEMO mode
        res_demo = await ac.post("/api/v1/market/set-mode", json={"mode": "SYNTHETIC_DEMO"})
        assert res_demo.status_code == 200
