import asyncio
import datetime
import json
import logging
from typing import Callable, Dict, List, Optional
import websockets
from backend.app.core.config import settings
from backend.app.services.market_data.aggregator import Tick
from backend.app.services.market_data.telemetry import telemetry_manager
from backend.app.services.market_data.universe import universe_manager
from backend.app.services.market_data.proto import MarketDataFeedV3_pb2

logger = logging.getLogger("orderflow.upstox_ws")


class UpstoxWebSocketClient:
    """
    Official Upstox WebSocket V3 streaming client.
    Connects to wss://api.upstox.com/v3/feed/market-data-feed
    Subscribes to all active NSE F&O cash equity and near-month futures instruments.
    Decodes binary Protobuf messages via MarketDataFeedV3_pb2.
    """

    WS_URL = "wss://api.upstox.com/v3/feed/market-data-feed"

    def __init__(self, access_token: Optional[str] = None):
        self.access_token = access_token or settings.UPSTOX_ACCESS_TOKEN
        self.is_connected = False
        self.is_running = False
        self._ws: Optional[websockets.WebSocketClientProtocol] = None
        self._on_tick_callbacks: List[Callable[[Tick], None]] = []
        self.received_frames: int = 0
        self.bad_frames: int = 0

    def register_tick_listener(self, callback: Callable[[Tick], None]):
        self._on_tick_callbacks.append(callback)

    async def connect(self):
        """Establishes authenticated WebSocket connection with exponential backoff"""
        if not self.access_token:
            logger.warning("Upstox access token missing. Live WebSocket requires valid token.")
            return

        self.is_running = True
        backoff = 1

        while self.is_running:
            try:
                headers = {"Authorization": f"Bearer {self.access_token}"}
                logger.info(f"Connecting to Upstox WebSocket V3 at {self.WS_URL}...")

                async with websockets.connect(
                    self.WS_URL,
                    extra_headers=headers,
                    ping_interval=30,
                    ping_timeout=10,
                    max_size=10 * 1024 * 1024
                ) as ws:
                    self._ws = ws
                    self.is_connected = True
                    backoff = 1
                    logger.info("Successfully connected to Upstox WebSocket V3!")

                    # Subscribe to mapped instruments
                    await self._subscribe_instruments(ws)

                    # Binary Protobuf message loop
                    async for message in ws:
                        if not self.is_running:
                            break
                        self._handle_message(message)

            except (websockets.ConnectionClosed, Exception) as e:
                self.is_connected = False
                logger.warning(f"Upstox WebSocket disconnected: {e}. Reconnecting in {backoff}s...")
                await asyncio.sleep(backoff)
                backoff = min(60, backoff * 2)

    async def _subscribe_instruments(self, ws):
        """Subscribes to all dynamically discovered F&O equity and futures instruments"""
        instrument_keys = []
        for sym in universe_manager.get_all_symbols():
            meta = universe_manager.get_meta(sym)
            if meta:
                if meta.trading_symbol:
                    instrument_keys.append(meta.trading_symbol)
                if meta.trading_symbol_fut:
                    instrument_keys.append(meta.trading_symbol_fut)

        sub_message = {
            "guid": "orderflow_live_sub",
            "method": "sub",
            "params": {
                "mode": "full",
                "instrumentKeys": instrument_keys
            }
        }
        await ws.send(json.dumps(sub_message))
        logger.info(f"Subscribed to {len(instrument_keys)} Upstox instruments (Cash + Futures).")

    def _handle_message(self, message):
        """Decodes binary Protobuf frames via MarketDataFeedV3_pb2"""
        now = datetime.datetime.now(datetime.timezone.utc)
        self.received_frames += 1

        try:
            if isinstance(message, bytes):
                feed_response = MarketDataFeedV3_pb2.FeedResponse()
                feed_response.ParseFromString(message)

                for key, feed in feed_response.feeds.items():
                    # Extract ticker or ISIN from instrument key
                    sym = key.split("|")[-1]

                    # Check for full feed or LTPC feed
                    ltp = None
                    vol = 0
                    oi = None

                    if feed.HasField("marketFF"):
                        ff = feed.marketFF
                        if ff.HasField("ltpc"):
                            ltp = ff.ltpc.ltp
                        vol = ff.v
                        if ff.HasField("oi"):
                            oi = int(ff.oi)

                    elif feed.HasField("ltpc"):
                        ltp = feed.ltpc.ltp

                    if ltp:
                        tick = Tick(
                            symbol=sym,
                            timestamp=now,
                            ltp=float(ltp),
                            volume=int(vol),
                            open_interest=oi,
                            bid=round(float(ltp) - 0.05, 2),
                            ask=round(float(ltp) + 0.05, 2)
                        )
                        telemetry_manager.record_tick(sym, now)
                        for cb in self._on_tick_callbacks:
                            cb(tick)

            elif isinstance(message, str):
                # Fallback for text JSON messages (e.g. subscription acknowledgments)
                data = json.loads(message)
                logger.debug(f"Received Upstox text message: {data.get('type') or 'ack'}")

        except Exception as e:
            self.bad_frames += 1
            logger.debug(f"Error parsing Upstox Protobuf frame: {e}")

    def disconnect(self):
        self.is_running = False
        self.is_connected = False
        if self._ws:
            asyncio.create_task(self._ws.close())


upstox_ws_client = UpstoxWebSocketClient()
