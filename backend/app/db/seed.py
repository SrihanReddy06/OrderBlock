import datetime
import random
from typing import Dict, List
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from backend.app.db.models import Instrument, HistoricalDaily
from backend.app.services.market_data.universe import universe_manager
from backend.app.core.logging import logger


async def seed_instruments_and_baselines(db: AsyncSession):
    """
    Seeds all NSE F&O instruments into the database and generates 35 completed
    historical daily sessions (50 calendar days) to calculate and freeze
    the official ADR (Average Daily Range) baseline for every stock.
    """
    logger.info("Checking database instruments seed...")
    result = await db.execute(select(Instrument).limit(1))
    if result.scalars().first() is not None:
        logger.info("Instruments already seeded.")
        return

    logger.info("Seeding F&O universe and 35-session historical daily bars...")
    random.seed(1337)
    today = datetime.date.today()

    for symbol in universe_manager.get_all_symbols():
        meta = universe_manager.get_meta(symbol)
        if not meta:
            continue

        base_price = meta.base_price
        typical_adr = base_price * (meta.typical_adr_pct / 100.0)

        # Create Instrument
        inst = Instrument(
            symbol=meta.symbol,
            trading_symbol=meta.trading_symbol,
            company_name=meta.company_name,
            sector=meta.sector,
            lot_size=meta.lot_size,
            tick_size=meta.tick_size,
            is_fno_eligible=True,
            has_event_today=meta.has_event_today,
            adr_50=round(typical_adr, 2)
        )
        db.add(inst)

        # Generate 35 completed historical daily candles
        daily_ranges: List[float] = []
        curr_price = base_price
        for day_offset in range(35, 0, -1):
            bar_date = today - datetime.timedelta(days=int(day_offset * 1.4))  # Skip weekends approx
            day_adr = typical_adr * random.uniform(0.75, 1.25)
            day_open = round(curr_price * (1 + random.uniform(-0.01, 0.01)), 2)
            day_high = round(day_open + (day_adr * random.uniform(0.4, 0.7)), 2)
            day_low = round(day_open - (day_adr * random.uniform(0.3, 0.6)), 2)
            day_close = round(random.uniform(day_low, day_high), 2)
            curr_price = day_close
            d_range = round(day_high - day_low, 2)
            daily_ranges.append(d_range)

            hist = HistoricalDaily(
                symbol=meta.symbol,
                date=bar_date,
                open=day_open,
                high=day_high,
                low=day_low,
                close=day_close,
                volume=random.randint(500000, 10000000),
                daily_range=d_range
            )
            db.add(hist)

        # Precise frozen 35-day ADR
        frozen_adr = round(sum(daily_ranges) / len(daily_ranges), 2)
        inst.adr_50 = frozen_adr

    await db.commit()
    logger.info("Successfully seeded all instruments and frozen ADR baselines.")
