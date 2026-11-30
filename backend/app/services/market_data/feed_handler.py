import asyncio
import logging
from typing import Callable, Optional
from backend.app.core.config import settings
from backend.app.services.market_data.replay import market_simulator
from backend.app.services.market_data.aggregator import Tick
from backend.app.services.market_data.telemetry import telemetry_manager
from backend.app.services.market_data.live_sync import live_synchronizer
from backend.app.services.market_data.upstox_client import upstox_ws_client

logger = logging.getLogger("orderflow.feed")


class MarketDataFeedHandler:
    """
    Unified router providing ticks to the application.
    Supports live exchange quotes + Upstox WebSocket V3 for real-time live trading,
    and switches to MarketSimulationEngine for demo/replay modes.
    """

    def __init__(self):
        self.mode = settings.MARKET_DATA_MODE  # 'LIVE', 'REPLAY', 'SYNTHETIC_DEMO'
        self.is_running = False
        self._on_tick_callbacks: list[Callable[[Tick], None]] = []
        self._simulation_task: Optional[asyncio.Task] = None

    def register_tick_listener(self, callback: Callable[[Tick], None]):
        self._on_tick_callbacks.append(callback)

    async def start(self):
        self.is_running = True
        logger.info(f"Starting Market Data Feed Handler in mode: {self.mode}")

        if self.mode == "LIVE":
            await self.switch_to_live_mode()
        else:
            # Pre-generate 15 bars of 5m candles for instant structure analysis
            market_simulator.bootstrap_historical_bars(completed_5m_bars_count=15)
            self._simulation_task = asyncio.create_task(self._run_simulation_loop())

    async def switch_to_live_mode(self) -> int:
        """Switches feed to LIVE mode, fetches real exchange quotes, and sets up live polling"""
        self.mode = "LIVE"
        telemetry_manager.set_mode("LIVE")

        # Stop simulation loop if running
        if self._simulation_task and not self._simulation_task.done():
            self._simulation_task.cancel()
            self._simulation_task = None

        logger.info("Switching to LIVE market feed. Syncing real exchange quotes...")
        # Fetch real quotes for all 86 instruments immediately
        count = await live_synchronizer.sync_universe_quotes()
        live_synchronizer.start_live_polling(interval_seconds=15)

        # If Upstox token is available, also connect live WebSocket stream
        if settings.UPSTOX_ACCESS_TOKEN:
            asyncio.create_task(upstox_ws_client.connect())

        return count

    async def switch_to_demo_mode(self):
        """Switches feed back to SYNTHETIC_DEMO mode"""
        self.mode = "SYNTHETIC_DEMO"
        telemetry_manager.set_mode("SYNTHETIC_DEMO")
        live_synchronizer.stop_live_polling()
        upstox_ws_client.disconnect()

        if not self._simulation_task or self._simulation_task.done():
            self._simulation_task = asyncio.create_task(self._run_simulation_loop())

    async def _run_simulation_loop(self):
        """Simulates minute updates (ticking every 5 seconds for responsive UI/testing)"""
        while self.is_running and self.mode in ("SYNTHETIC_DEMO", "REPLAY"):
            try:
                snapshot = market_simulator.generate_next_minute_snapshot()
                for tick in snapshot.values():
                    for cb in self._on_tick_callbacks:
                        try:
                            cb(tick)
                        except Exception as cb_err:
                            logger.error(f"Error in tick callback: {cb_err}")
                await asyncio.sleep(5)  # 5 seconds per simulated market minute
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error in simulation loop: {e}")
                await asyncio.sleep(5)

    def stop(self):
        self.is_running = False
        live_synchronizer.stop_live_polling()
        upstox_ws_client.disconnect()
        if self._simulation_task:
            self._simulation_task.cancel()
        logger.info("Market Data Feed Handler stopped.")


feed_handler = MarketDataFeedHandler()
