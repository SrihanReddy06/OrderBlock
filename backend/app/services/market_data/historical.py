import asyncio
import datetime
import logging
from typing import Dict, List, Optional
import httpx
from backend.app.core.config import settings

logger = logging.getLogger("orderflow.upstox_historical")


class UpstoxHistoricalClient:
    """
    Client for Upstox Historical Candle API V3.
    Retrieves daily and intraday (1m, 5m) candles with rate limit handling.
    """

    BASE_URL = "https://api.upstox.com/v2/historical-candle"

    def __init__(self, access_token: Optional[str] = None):
        self.access_token = access_token or settings.UPSTOX_ACCESS_TOKEN

    async def get_historical_candles(
        self,
        instrument_key: str,
        interval: str = "day",  # '1minute', '30minute', 'day', 'week', 'month'
        to_date: str = "",
        from_date: str = ""
    ) -> List[Dict]:
        """
        Fetches historical candles from Upstox API V3.
        Returns list of candle dicts formatted as [timestamp, open, high, low, close, volume, oi]
        """
        if not self.access_token:
            logger.warning("No Upstox access token configured; live API fetch skipped.")
            return []

        url = f"{self.BASE_URL}/{instrument_key}/{interval}/{to_date}/{from_date}"
        headers = {
            "Accept": "application/json",
            "Authorization": f"Bearer {self.access_token}"
        }

        async with httpx.AsyncClient(timeout=10.0) as client:
            try:
                response = await client.get(url, headers=headers)
                if response.status_code == 200:
                    data = response.json()
                    candles = data.get("data", {}).get("candles", [])
                    return candles
                elif response.status_code == 429:
                    logger.warning("Upstox Rate Limit hit. Backing off.")
                    await asyncio.sleep(2.0)
                    return []
                else:
                    logger.error(f"Upstox API returned error {response.status_code}: {response.text}")
                    return []
            except Exception as e:
                logger.error(f"Upstox historical fetch failed: {e}")
                return []
