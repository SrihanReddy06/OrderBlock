import pytest
from sqlalchemy import select
from backend.app.db.session import init_db, AsyncSessionLocal
from backend.app.db.models import Instrument, HistoricalDaily
from backend.app.db.seed import seed_instruments_and_baselines


@pytest.mark.asyncio
async def test_database_init_and_seed():
    # 1. Initialize DB tables
    await init_db()

    # 2. Seed instruments and historical ADRs
    async with AsyncSessionLocal() as session:
        await seed_instruments_and_baselines(session)

    # 3. Query instruments and verify
    async with AsyncSessionLocal() as session:
        inst_res = await session.execute(select(Instrument))
        instruments = inst_res.scalars().all()
        assert len(instruments) >= 50

        # Check HDFCBANK
        hdfc_res = await session.execute(select(Instrument).where(Instrument.symbol == "HDFCBANK"))
        hdfc = hdfc_res.scalars().first()
        assert hdfc is not None
        assert hdfc.sector == "BANKING"
        assert hdfc.adr_50 > 10.0  # Positive frozen ADR

        # Check historical daily bars
        hist_res = await session.execute(select(HistoricalDaily).where(HistoricalDaily.symbol == "HDFCBANK"))
        bars = hist_res.scalars().all()
        assert len(bars) == 35  # Exactly 35 trading sessions
