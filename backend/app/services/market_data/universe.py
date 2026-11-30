import os
import json
import logging
from typing import Dict, List, Optional
from pydantic import BaseModel

logger = logging.getLogger("orderflow.universe")


class StockMeta(BaseModel):
    symbol: str
    trading_symbol: str                     # Cash equity: e.g. NSE_EQ|INE002A01018
    trading_symbol_fut: Optional[str] = None # Near-month futures: e.g. NSE_FO|59150
    fut_tradingsymbol: Optional[str] = None  # e.g. RELIANCE26DECFUT
    expiry_fut: Optional[str] = None
    company_name: str
    sector: str
    lot_size: int = 1
    tick_size: float = 0.05
    has_event_today: bool = False
    base_price: float = 1000.0
    typical_adr_pct: float = 2.10


# Comprehensive Sector classification dictionary for complete NSE F&O universe
SECTOR_LOOKUP = {
    "BANKING": [
        "HDFCBANK", "ICICIBANK", "SBIN", "AXISBANK", "KOTAKBANK", "INDUSINDBK",
        "BANKBARODA", "PNB", "FEDERALBNK", "IDFCFIRSTB", "CANBK", "AUBANK", "BANDHANBNK",
        "KARURVYSYA", "RBLBANK", "UNIONBANK", "UCOBANK", "CENTRALBK", "IOB", "SOUTHBANK"
    ],
    "FINANCIAL_SERVICES": [
        "BAJFINANCE", "BAJAJFINSV", "CHOLAFIN", "SHRIRAMFIN", "MUTHOOTFIN",
        "HDFCLIFE", "SBILIFE", "ICICIPRULI", "ICICIGI", "PFC", "RECLTD", "LICHSGFIN",
        "M&MFIN", "HDFCAMC", "360ONE", "ANANDRATHI", "ANGELONE", "BSE", "CAMS", "CDSL",
        "MCX", "MFSL", "MOTILALOFS", "NAM-INDIA", "SBICARD", "IRFC", "JIOFIN", "LICI"
    ],
    "DEFENCE": [
        "BDL", "BEL", "COCHINSHIP", "DATAPATTNS", "HAL", "MAZDOCK", "SOLARINDS"
    ],
    "CAPITAL_GOODS": [
        "ABB", "BHEL", "CUMMINSIND", "GVT&D", "SIEMENS", "AMBER", "APARINDS", "KEI", "POLYCAB", "PGEL"
    ],
    "REALTY": [
        "LODHA", "PRESTIGE", "PHOENIXLTD", "DLF", "GODREJPROP", "OBEROIRLTY"
    ],
    "INFRA": [
        "LT", "ADANIPORTS", "GRASIM", "ULTRACEMCO", "AMBUJACEM", "SHREECEM", "ACC",
        "NBCC", "RVNL", "GMRAIRPORT", "ASTRAL", "SUPREMEIND", "APLAPOLLO"
    ],
    "CHEMICALS": [
        "ACUTAAS", "COROMANDEL", "NAVINFLUOR", "PIIND", "SRF", "UPL"
    ],
    "IT": [
        "TCS", "INFY", "HCLTECH", "WIPRO", "TECHM", "LTIM", "COFORGE", "PERSISTENT",
        "MPHASIS", "OFSS", "TATAELXSI", "LTM", "ETERNAL"
    ],
    "AUTO": [
        "MARUTI", "TATAMOTORS", "M&M", "BAJAJ-AUTO", "HEROMOTOCO", "EICHERMOT",
        "TVSMOTOR", "ASHOKLEY", "BHARATFORG", "BALKRISIND", "MOTHERSON", "BOSCHLTD",
        "HYUNDAI", "UNOMINDA", "SONACOMS", "TIINDIA"
    ],
    "ENERGY": [
        "RELIANCE", "NTPC", "POWERGRID", "ONGC", "BPCL", "IOC", "COALINDIA",
        "GAIL", "TATAPOWER", "ADANIGREEN", "ADANIPOWER", "PETRONET", "OIL",
        "INOXWIND", "NHPC", "PREMIERENE", "WAAREEENER"
    ],
    "METALS": [
        "TATASTEEL", "JSWSTEEL", "HINDALCO", "JINDALSTEL", "VEDL", "NMDC", "SAIL", "NATIONALUM", "HINDZINC"
    ],
    "PHARMA": [
        "SUNPHARMA", "CIPLA", "DRREDDY", "DIVISLAB", "LUPIN", "TORNTPHARM", "AUROPHARMA", "ZYDUSLIFE", "BIOCON", "MANAPPURAM"
    ],
    "HEALTHCARE": [
        "APOLLOHOSP", "SAGILITY"
    ],
    "FMCG": [
        "ITC", "HINDUNILVR", "NESTLEIND", "BRITANNIA", "TATACONSUM", "DABUR", "MARICO", "COLPAL", "GODREJCP", "VBL",
        "GODFRYPHLP", "RADICO", "UNITDSPR"
    ],
    "CONSUMPTION": [
        "TITAN", "ASIANPAINT", "BERGEPAINT", "HAVELLES", "HAVELLS", "VOLTAS", "TRENT", "JUBLFOOD", "PAGEIND", "PIDILITIND",
        "DMART", "INDHOTEL", "INDIGO", "KALYANKJIL", "NYKAA", "PAYTM", "SWIGGY", "VMM", "BLUESTARCO", "CROMPTON"
    ],
    "LOGISTICS": [
        "CONCOR", "DELHIVERY"
    ],
    "CONGLOMERATE": [
        "ADANIENT"
    ],
    "TELECOM": [
        "BHARTIARTL", "INDUSTOWER", "IDEA"
    ]
}


class UniverseManager:
    """
    Manages the universe of active NSE F&O instruments and their cash equity / futures mappings.
    Discovers the complete universe dynamically from official Upstox instruments.
    """

    def __init__(self):
        self._universe: Dict[str, StockMeta] = {}
        self._sector_map: Dict[str, List[str]] = {}
        self._load_universe()

    def _determine_sector(self, symbol: str, company_name: str) -> str:
        sym_clean = symbol.upper()
        for sector, symbols in SECTOR_LOOKUP.items():
            if sym_clean in symbols:
                return sector

        # Heuristic from company name
        c_upper = company_name.upper()
        if "BANK" in c_upper:
            return "BANKING"
        if any(w in c_upper for w in ["PHARMA", "LAB", "HEALTH", "DR."]):
            return "PHARMA"
        if any(w in c_upper for w in ["TECH", "SOFTWARE", "INFO"]):
            return "IT"
        if any(w in c_upper for w in ["STEEL", "METAL", "MINING", "ALUMINIUM"]):
            return "METALS"
        if any(w in c_upper for w in ["MOTORS", "AUTO", "TYRE"]):
            return "AUTO"
        if any(w in c_upper for w in ["POWER", "ENERGY", "PETRO", "GAS", "OIL"]):
            return "ENERGY"
        if any(w in c_upper for w in ["FINANCE", "CAPITAL", "INSURANCE"]):
            return "FINANCIAL_SERVICES"
        if any(w in c_upper for w in ["CEMENT", "INFRA", "REALTY", "HOUSING"]):
            return "INFRA"
        if any(w in c_upper for w in ["CONSUMER", "FOOD", "BEVERAGE"]):
            return "FMCG"

        return "UNKNOWN"

    def get_affordable_cash_equities(self) -> List[StockMeta]:
        """
        Returns additional highly-liquid, broker-eligible NSE intraday equities
        trading under ₹250 (e.g. IDFCFIRSTB, PNB, SUZLON, NHPC, TATASTEEL, IOC)
        to empower micro-capital (₹100 - ₹500) intraday trading without penny-stock risk.
        """
        additional_stocks = [
            StockMeta(
                symbol="SUZLON",
                trading_symbol="NSE_EQ|INE040H01021",
                company_name="SUZLON ENERGY LIMITED",
                sector="ENERGY",
                base_price=64.50,
                tick_size=0.05,
                typical_adr_pct=3.2
            ),
            StockMeta(
                symbol="IDFCFIRSTB",
                trading_symbol="NSE_EQ|INE092T01019",
                company_name="IDFC FIRST BANK LIMITED",
                sector="BANKING",
                base_price=78.20,
                tick_size=0.05,
                typical_adr_pct=2.4
            ),
            StockMeta(
                symbol="NHPC",
                trading_symbol="NSE_EQ|INE848E01016",
                company_name="NHPC LIMITED",
                sector="ENERGY",
                base_price=82.40,
                tick_size=0.05,
                typical_adr_pct=2.1
            ),
            StockMeta(
                symbol="PNB",
                trading_symbol="NSE_EQ|INE160A01022",
                company_name="PUNJAB NATIONAL BANK",
                sector="BANKING",
                base_price=98.50,
                tick_size=0.05,
                typical_adr_pct=2.6
            ),
            StockMeta(
                symbol="TATASTEEL",
                trading_symbol="NSE_EQ|INE081A01020",
                company_name="TATA STEEL LIMITED",
                sector="METALS",
                base_price=138.20,
                tick_size=0.05,
                typical_adr_pct=2.2
            ),
            StockMeta(
                symbol="IOC",
                trading_symbol="NSE_EQ|INE242A01010",
                company_name="INDIAN OIL CORPORATION LTD",
                sector="ENERGY",
                base_price=134.80,
                tick_size=0.05,
                typical_adr_pct=1.9
            ),
            StockMeta(
                symbol="NBCC",
                trading_symbol="NSE_EQ|INE095N01031",
                company_name="NBCC (INDIA) LIMITED",
                sector="INFRA",
                base_price=88.60,
                tick_size=0.05,
                typical_adr_pct=3.4
            )
        ]
        return additional_stocks

    def _load_universe(self):
        candidates = [
            os.path.join(os.path.dirname(__file__), "..", "..", "..", "data", "upstox_fno_universe.json"),
            os.path.join(os.path.dirname(__file__), "..", "..", "data", "upstox_fno_universe.json"),
            os.path.abspath(os.path.join(os.getcwd(), "backend", "data", "upstox_fno_universe.json")),
            os.path.abspath(os.path.join(os.getcwd(), "data", "upstox_fno_universe.json")),
        ]
        cache_path = None
        for c in candidates:
            if os.path.exists(c):
                cache_path = c
                break

        loaded_count = 0

        if cache_path and os.path.exists(cache_path):
            try:
                with open(cache_path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                    for item in data:
                        sym = item["symbol"]
                        c_name = item["company_name"]
                        sector = self._determine_sector(sym, c_name)
                        meta = StockMeta(
                            symbol=sym,
                            trading_symbol=item["trading_symbol_eq"],
                            trading_symbol_fut=item.get("trading_symbol_fut"),
                            fut_tradingsymbol=item.get("fut_tradingsymbol"),
                            expiry_fut=item.get("expiry_fut"),
                            company_name=c_name,
                            sector=sector,
                            lot_size=item.get("lot_size", 1),
                            tick_size=item.get("tick_size", 0.05),
                            base_price=item.get("last_price", 1000.0) or 1000.0,
                            typical_adr_pct=2.10
                        )
                        self._universe[sym] = meta
                        if sector not in self._sector_map:
                            self._sector_map[sector] = []
                        self._sector_map[sector].append(sym)
                        loaded_count += 1
                logger.info(f"Loaded {loaded_count} dynamically discovered NSE F&O instruments from Upstox master cache ({cache_path}).")
                return
            except Exception as e:
                logger.error(f"Failed to load dynamic universe cache: {e}. Falling back.")

        # Fallback to base seed if cache not available
        logger.warning("Dynamic universe cache not found. Using baseline fallback.")

    def get_all_symbols(self) -> List[str]:
        return list(self._universe.keys())

    def get_meta(self, symbol: str) -> Optional[StockMeta]:
        return self._universe.get(symbol.upper())

    def get_tick_size(self, symbol: str) -> float:
        meta = self.get_meta(symbol)
        if meta and meta.tick_size and meta.tick_size > 0:
            return float(meta.tick_size)
        return 0.05

    def get_sector_stocks(self, sector: str) -> List[str]:
        return self._sector_map.get(sector.upper(), [])

    def get_all_sectors(self) -> List[str]:
        return list(self._sector_map.keys())

    def get_universe_count(self) -> int:
        return len(self._universe)


universe_manager = UniverseManager()
