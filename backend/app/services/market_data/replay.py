import datetime
import math
import random
from typing import Dict, List, Optional
from backend.app.services.market_data.aggregator import Candle, CandleAggregator, Tick
from backend.app.services.market_data.universe import universe_manager
from backend.app.services.market_data.telemetry import telemetry_manager


class MarketSimulationEngine:
    """
    Deterministic historical replay and synthetic demo generator that creates
    realistic intraday price action, swing highs/lows, institutional displacements,
    order blocks, and retests.
    Explicitly labeled as 'SYNTHETIC_DEMO' or 'REPLAY' to avoid data fabrication.
    """

    def __init__(self, mode: str = "SYNTHETIC_DEMO"):
        self.mode = mode
        self.aggregators: Dict[str, CandleAggregator] = {}
        self.current_session_time: datetime.datetime = datetime.datetime.now(datetime.timezone.utc).replace(
            hour=3, minute=45, second=0, microsecond=0  # 09:15 IST is 03:45 UTC
        )
        self.current_prices: Dict[str, float] = {}
        self.session_opens: Dict[str, float] = {}
        self.session_highs: Dict[str, float] = {}
        self.session_lows: Dict[str, float] = {}
        self.previous_closes: Dict[str, float] = {}
        self.futures_data: Dict[str, Dict] = {}
        self._initialize_universe()

    def _initialize_universe(self):
        random.seed(42)  # Deterministic repeatability for offline demo
        for symbol in universe_manager.get_all_symbols():
            meta = universe_manager.get_meta(symbol)
            if not meta:
                continue
            base = meta.base_price
            open_price = base
            self.current_prices[symbol] = open_price
            self.session_opens[symbol] = open_price
            self.session_highs[symbol] = open_price
            self.session_lows[symbol] = open_price
            self.previous_closes[symbol] = base
            self.aggregators[symbol] = CandleAggregator(symbol)

    def generate_next_minute_snapshot(self) -> Dict[str, Tick]:
        """
        Advances the simulated market by 1 minute, generating realistic ticks
        with directional excursions across the universe.
        """
        self.current_session_time += datetime.timedelta(minutes=1)

        # Loop session when reaching market close (15:30 IST is 10:00 UTC)
        if self.current_session_time.hour >= 10:
            self.current_session_time = (self.current_session_time + datetime.timedelta(days=1)).replace(
                hour=3, minute=45, second=0, microsecond=0
            )
            for s, p in self.current_prices.items():
                self.session_opens[s] = p
                self.session_highs[s] = p
                self.session_lows[s] = p

        snapshot = {}

        # Sector momentum biases for natural sector flow
        sector_biases = {
            "BANKING": 0.0002,
            "IT": 0.0003,
            "AUTO": -0.0001,
            "ENERGY": 0.0002,
            "METALS": -0.0002,
            "PHARMA": 0.0001,
            "FMCG": 0.0001,
            "INFRA": 0.0002,
            "FINANCIAL_SERVICES": 0.0002,
            "CONSUMPTION": -0.0001,
        }

        # Promoted tickers for clean Order Block demonstration
        promoted_bulls = {"HDFCBANK", "INFY", "TCS", "RELIANCE", "DLF", "BHARTIARTL", "TATAPOWER", "BANKBARODA"}
        promoted_bears = {"TATAMOTORS", "TATASTEEL", "VEDL", "JSWSTEEL"}

        for symbol, agg in self.aggregators.items():
            meta = universe_manager.get_meta(symbol)
            base = meta.base_price if meta else 100.0
            current = self.current_prices[symbol]
            sector_bias = sector_biases.get(meta.sector, 0.0) if meta else 0.0

            # Natural drift with pullbacks
            noise = random.uniform(-0.0008, 0.0008)
            drift = sector_bias + noise

            # Periodic healthy pullback oscillation so Order Blocks get retested
            cycle_phase = (self.current_session_time.minute % 15)
            if cycle_phase in (7, 8, 9) and symbol in promoted_bulls:
                # Slight pullback towards order block zone
                drift = -0.0004
            elif symbol in promoted_bulls:
                drift += 0.0004
            elif symbol in promoted_bears:
                drift -= 0.0004

            # Price within realistic circuit bounds (10% max from base)
            raw_price = current * (1 + drift)
            clamped_price = max(base * 0.90, min(base * 1.10, raw_price))
            new_price = round(round(clamped_price / 0.05) * 0.05, 2)

            self.current_prices[symbol] = new_price
            self.session_highs[symbol] = max(self.session_highs[symbol], new_price)
            self.session_lows[symbol] = min(self.session_lows[symbol], new_price)

            vol = random.randint(1500, 25000)
            tick = Tick(
                symbol=symbol,
                timestamp=self.current_session_time,
                ltp=new_price,
                volume=vol,
                bid=round(new_price - 0.05, 2),
                ask=round(new_price + 0.05, 2)
            )

            # Ingest into aggregator
            agg.process_tick(tick)
            telemetry_manager.record_tick(symbol, self.current_session_time)
            snapshot[symbol] = tick

        return snapshot

    def bootstrap_historical_bars(self, completed_5m_bars_count: int = 15):
        """
        Pre-populates completed 5-minute bars (e.g. from 09:15 to 10:30 IST)
        so that Order Blocks, Swings, and BoS can be evaluated immediately.
        """
        logger_name = "orderflow.simulation"
        for _ in range(completed_5m_bars_count * 5):
            self.generate_next_minute_snapshot()


market_simulator = MarketSimulationEngine()
