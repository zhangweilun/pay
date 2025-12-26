"""Unified price monitoring for multiple DEXs."""

import asyncio
from typing import Dict, Optional, List
from dataclasses import dataclass, asdict
from datetime import datetime

from src.monitor.raydium import RaydiumMonitor
from src.monitor.jupiter import JupiterMonitor
from src.config.settings import TradingPair


@dataclass
class PriceData:
    """Unified price data from all DEXs."""

    base_token: str
    base_token_symbol: str
    quote_token: str
    quote_token_symbol: str
    raydium_price: Optional[float]
    jupiter_price: Optional[float]
    timestamp: datetime


class PriceMonitor:
    """Unified price monitor for Raydium and Jupiter."""

    def __init__(
        self,
        raydium_api_url: str,
        jupiter_api_url: str,
        jupiter_swap_url: str,
    ):
        """
        Initialize price monitor.

        Args:
            raydium_api_url: Raydium API endpoint
            jupiter_api_url: Jupiter price API endpoint
            jupiter_swap_url: Jupiter swap quote API endpoint
        """
        self.raydium = RaydiumMonitor(raydium_api_url)
        self.jupiter = JupiterMonitor(jupiter_api_url, jupiter_swap_url)
        self.price_history: List[PriceData] = []

    async def initialize(self):
        """Initialize the monitors and fetch initial data."""
        # Initialize Raydium liquidity cache
        await self.raydium.update_liquidity_cache()
        await asyncio.sleep(1)  # Give some time for initialization

    async def get_prices(self, pair: TradingPair) -> PriceData:
        """
        Get prices from both DEXs for a trading pair.

        Args:
            pair: Trading pair configuration

        Returns:
            Unified price data
        """
        # Fetch prices concurrently
        raydium_price, jupiter_price = await asyncio.gather(
            self.raydium.get_price(pair.base_token, pair.quote_token),
            self.jupiter.get_price(pair.base_token),
        )

        price_data = PriceData(
            base_token=pair.base_token,
            base_token_symbol=pair.base_token_symbol,
            quote_token=pair.quote_token,
            quote_token_symbol=pair.quote_token_symbol,
            raydium_price=raydium_price,
            jupiter_price=jupiter_price,
            timestamp=datetime.now(),
        )

        # Store in history
        self.price_history.append(price_data)

        # Limit history size
        if len(self.price_history) > 1000:
            self.price_history = self.price_history[-1000:]

        return price_data

    async def get_all_prices(
        self,
        pairs: List[TradingPair],
    ) -> List[PriceData]:
        """
        Get prices for multiple trading pairs.

        Args:
            pairs: List of trading pairs

        Returns:
            List of price data for all pairs
        """
        tasks = [self.get_prices(pair) for pair in pairs]
        return await asyncio.gather(*tasks)

    def get_latest_price(
        self,
        base_token: str,
        quote_token: str,
    ) -> Optional[PriceData]:
        """
        Get the most recent price data for a pair.

        Args:
            base_token: Base token mint
            quote_token: Quote token mint

        Returns:
            Latest price data or None
        """
        for data in reversed(self.price_history):
            if data.base_token == base_token and data.quote_token == quote_token:
                return data
        return None

    async def get_arbitrage_opportunity(
        self,
        pair: TradingPair,
        min_profit_threshold: float = 0.5,
    ) -> Optional[dict]:
        """
        Check for arbitrage opportunity between Raydium and Jupiter.

        Args:
            pair: Trading pair configuration
            min_profit_threshold: Minimum profit threshold percentage

        Returns:
            Arbitrage opportunity data or None
        """
        try:
            price_data = await self.get_prices(pair)

            if not price_data.raydium_price or not price_data.jupiter_price:
                return None

            # Calculate price difference
            price_diff = abs(price_data.raydium_price - price_data.jupiter_price)
            avg_price = (price_data.raydium_price + price_data.jupiter_price) / 2

            if avg_price == 0:
                return None

            # Calculate profit percentage
            profit_percentage = (price_diff / avg_price) * 100

            if profit_percentage < min_profit_threshold:
                return None

            # Determine direction
            buy_dex = "jupiter" if price_data.jupiter_price < price_data.raydium_price else "raydium"
            sell_dex = "raydium" if price_data.jupiter_price < price_data.raydium_price else "jupiter"

            return {
                "pair": f"{pair.base_token_symbol}/{pair.quote_token_symbol}",
                "buy_dex": buy_dex,
                "sell_dex": sell_dex,
                "raydium_price": price_data.raydium_price,
                "jupiter_price": price_data.jupiter_price,
                "price_diff": price_diff,
                "profit_percentage": profit_percentage,
                "timestamp": price_data.timestamp.isoformat(),
            }
        except Exception as e:
            raise RuntimeError(f"Failed to check arbitrage opportunity: {e}")

    async def close(self):
        """Close all monitors."""
        await self.raydium.close()
        await self.jupiter.close()
