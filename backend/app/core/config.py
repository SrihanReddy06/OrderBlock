from typing import List, Optional
from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import Field


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    APP_NAME: str = "OrderFlow"
    ENVIRONMENT: str = "development"
    DEBUG: bool = True
    API_V1_PREFIX: str = "/api/v1"
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # Database
    DATABASE_URL: str = "sqlite+aiosqlite:///./orderflow.db"

    # Redis
    REDIS_URL: str = "redis://localhost:6379/0"

    # Upstox V3 Configuration
    UPSTOX_API_KEY: Optional[str] = None
    UPSTOX_API_SECRET: Optional[str] = None
    UPSTOX_REDIRECT_URI: str = "http://localhost:8000/api/v1/market/upstox/callback"
    UPSTOX_ACCESS_TOKEN: Optional[str] = None

    # Market Data Mode: 'LIVE', 'REPLAY', 'SYNTHETIC_DEMO'
    MARKET_DATA_MODE: str = "SYNTHETIC_DEMO"

    # Quant Baseline & Strategy Configurations
    ADR_LOOKBACK_SESSIONS: int = 35  # ~50 calendar days
    MAX_PICKS_PER_SECTOR: int = 1    # Strict sector diversification limit
    DEFAULT_TICK_SIZE: float = 0.05  # Default NSE cash equity tick
    ASYMMETRY_RATIO_MIN: float = 2.0 # 2:1 Dominance filter

    # Intraday Advisor Defaults
    DEFAULT_CAPITAL: float = 1000.00
    DEFAULT_BROKER: str = "GROWW"
    DEFAULT_RISK_PCT: float = 1.00
    DEFAULT_MIN_NET_RR: float = 1.50
    MAX_SLIPPAGE_BPS: float = 5.0

    # CORS
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:8000",
        "*"
    ]


settings = Settings()
