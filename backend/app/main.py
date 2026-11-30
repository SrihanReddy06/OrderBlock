import asyncio
import datetime
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.app.core.config import settings
from backend.app.core.logging import logger
from backend.app.db.session import init_db, AsyncSessionLocal
from backend.app.db.seed import seed_instruments_and_baselines
from backend.app.services.market_data.feed_handler import feed_handler
from backend.app.services.trading.monitor import trade_monitor
from backend.app.api.v1.websocket import ws_hub, router as ws_router
from backend.app.api.v1.market import router as market_router
from backend.app.api.v1.terminal import router as terminal_router
from backend.app.api.v1.advisor import router as advisor_router
from backend.app.api.v1.monitor import router as monitor_router
from backend.app.api.v1.paper import router as paper_router
from backend.app.api.v1.journal import router as journal_router
from backend.app.api.v1.backtest import router as backtest_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup sequence
    logger.info("Initializing OrderFlow application...")

    # 1. Initialize database & seed universe
    await init_db()
    async with AsyncSessionLocal() as session:
        await seed_instruments_and_baselines(session)

    # 2. Register tick broadcast listener
    def on_market_tick(tick):
        # Update live monitor
        trade_monitor.process_tick(tick.symbol, tick.ltp)
        # Broadcast over WebSocket asynchronously
        asyncio.create_task(
            ws_hub.broadcast({
                "type": "TICK",
                "symbol": tick.symbol,
                "ltp": tick.ltp,
                "volume": tick.volume,
                "timestamp": tick.timestamp.isoformat()
            })
        )

    feed_handler.register_tick_listener(on_market_tick)

    # 3. Start market data engine
    await feed_handler.start()

    # 4. Load genuine baseline strategy validations from disk
    try:
        from backend.app.services.quant.strategies.engine import StrategyBacktestEngine
        StrategyBacktestEngine.load_baseline_validations()
        logger.info("Loaded genuine baseline strategy validations from disk archives.")
    except Exception as e:
        logger.error(f"Failed to load baseline strategy validations: {e}")

    logger.info("OrderFlow background services initialized successfully.")

    yield

    # Shutdown sequence
    logger.info("Shutting down OrderFlow application...")
    feed_handler.stop()


app = FastAPI(
    title=settings.APP_NAME,
    description="Professional OrderBlock Trading Terminal with Capital-Aware Intraday Personal Advisor",
    version="1.0.0",
    lifespan=lifespan
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount API Routers
app.include_router(market_router, prefix=settings.API_V1_PREFIX)
app.include_router(terminal_router, prefix=settings.API_V1_PREFIX)
app.include_router(advisor_router, prefix=settings.API_V1_PREFIX)
app.include_router(monitor_router, prefix=settings.API_V1_PREFIX)
app.include_router(paper_router, prefix=settings.API_V1_PREFIX)
app.include_router(journal_router, prefix=settings.API_V1_PREFIX)
app.include_router(backtest_router, prefix=settings.API_V1_PREFIX)
app.include_router(ws_router)


@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "app": settings.APP_NAME,
        "mode": settings.MARKET_DATA_MODE,
        "timestamp": datetime.datetime.now(datetime.timezone.utc).isoformat()
    }
