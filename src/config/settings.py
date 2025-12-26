"""Configuration management for Solana DEX Arbitrage Bot."""

from typing import List
from pydantic import BaseModel, Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class TradingPair(BaseModel):
    """Trading pair configuration."""

    base_token: str = Field(..., description="Base token mint address or symbol")
    quote_token: str = Field(..., description="Quote token mint address or symbol")
    base_token_symbol: str = Field(..., description="Base token symbol (e.g., 'SOL')")
    quote_token_symbol: str = Field(..., description="Quote token symbol (e.g., 'USDC')")


class SolanaConfig(BaseModel):
    """Solana blockchain configuration."""

    rpc_url: str = Field(..., description="Solana RPC endpoint URL")
    ws_url: str | None = Field(None, description="Solana WebSocket endpoint URL")
    commitment: str = Field("confirmed", description="Transaction commitment level")


class ArbitrageConfig(BaseModel):
    """Arbitrage strategy configuration."""

    min_profit_threshold: float = Field(
        default=0.5,
        ge=0.0,
        description="Minimum profit threshold percentage (e.g., 0.5 for 0.5%)",
    )
    max_slippage: float = Field(
        default=1.0,
        ge=0.0,
        le=100.0,
        description="Maximum allowed slippage percentage",
    )
    max_trade_amount: float = Field(
        default=1.0,
        gt=0.0,
        description="Maximum trade amount in SOL",
    )
    min_trade_amount: float = Field(
        default=0.01,
        gt=0.0,
        description="Minimum trade amount in SOL",
    )
    price_check_interval: int = Field(
        default=2,
        gt=0,
        description="Price check interval in seconds",
    )


class DexConfig(BaseModel):
    """DEX configuration."""

    raydium_api_url: str = Field(
        default="https://api.raydium.io/v2/sdk/liquidity/mainnet.json",
        description="Raydium API endpoint",
    )
    jupiter_api_url: str = Field(
        default="https://price.jup.ag/v6/price",
        description="Jupiter price API endpoint",
    )
    jupiter_swap_url: str = Field(
        default="https://quote-api.jup.ag/v6/quote",
        description="Jupiter swap quote API endpoint",
    )


class LogConfig(BaseModel):
    """Logging configuration."""

    level: str = Field(default="INFO", description="Log level (DEBUG, INFO, WARNING, ERROR)")
    log_file: str = Field(default="logs/arbitrage.log", description="Log file path")
    max_file_size: int = Field(default=10 * 1024 * 1024, description="Max log file size in bytes")
    backup_count: int = Field(default=5, description="Number of backup log files")


class DatabaseConfig(BaseModel):
    """Database configuration."""

    path: str = Field(default="data/arbitrage.db", description="Database file path")


class Settings(BaseSettings):
    """Main application settings."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # Wallet
    wallet_private_key: str = Field(..., description="Wallet private key (hex encoded)")

    # Network
    network: str = Field(default="mainnet", description="Solana network (mainnet/devnet)")

    # Sub-configurations
    solana: SolanaConfig
    arbitrage: ArbitrageConfig = Field(default_factory=ArbitrageConfig)
    dex: DexConfig = Field(default_factory=DexConfig)
    logging: LogConfig = Field(default_factory=LogConfig)
    database: DatabaseConfig = Field(default_factory=DatabaseConfig)

    # Trading pairs
    trading_pairs: List[TradingPair] = Field(
        default_factory=lambda: [
            TradingPair(
                base_token="So11111111111111111111111111111111111111112",
                quote_token="EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v",
                base_token_symbol="SOL",
                quote_token_symbol="USDC",
            ),
        ],
    )

    def get_solana_config(self) -> SolanaConfig:
        """Get Solana configuration."""
        if self.network == "devnet":
            return SolanaConfig(
                rpc_url="https://api.devnet.solana.com",
                ws_url="wss://api.devnet.solana.com",
                commitment="confirmed",
            )
        return self.solana


def load_settings() -> Settings:
    """Load and validate settings from environment variables."""
    return Settings()
