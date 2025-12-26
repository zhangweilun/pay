"""Raydium DEX price monitoring."""

import asyncio
import aiohttp
from typing import Dict, Optional
from dataclasses import dataclass


@dataclass
class RaydiumPriceData:
    """Raydium price data."""

    base_token: str
    quote_token: str
    price: float
    liquidity: float
    timestamp: float


class RaydiumMonitor:
    """Monitor prices from Raydium DEX."""

    def __init__(self, api_url: str):
        """
        Initialize Raydium monitor.

        Args:
            api_url: Raydium API endpoint
        """
        self.api_url = api_url
        self.session: Optional[aiohttp.ClientSession] = None
        self._liquidity_cache: Dict[str, dict] = {}
        self._last_update = 0

    async def _get_session(self) -> aiohttp.ClientSession:
        """Get or create aiohttp session."""
        if self.session is None or self.session.closed:
            self.session = aiohttp.ClientSession()
        return self.session

    async def _fetch_liquidity_data(self) -> dict:
        """
        Fetch liquidity data from Raydium.

        Returns:
            Liquidity data as dictionary
        """
        session = await self._get_session()
        try:
            async with session.get(self.api_url, timeout=aiohttp.ClientTimeout(total=30)) as response:
                if response.status == 200:
                    return await response.json()
                raise RuntimeError(f"Raydium API error: {response.status}")
        except Exception as e:
            raise RuntimeError(f"Failed to fetch Raydium liquidity data: {e}")

    async def update_liquidity_cache(self):
        """Update the liquidity data cache."""
        try:
            data = await self._fetch_liquidity_data()
            self._liquidity_cache = data
            self._last_update = asyncio.get_event_loop().time()
        except Exception as e:
            raise RuntimeError(f"Failed to update liquidity cache: {e}")

    def _find_pool(
        self,
        base_mint: str,
        quote_mint: str,
    ) -> Optional[dict]:
        """
        Find a pool in the liquidity data.

        Args:
            base_mint: Base token mint address
            quote_mint: Quote token mint address

        Returns:
            Pool data or None if not found
        """
        liquidity = self._liquidity_cache.get("liquidity", {})
        official = liquidity.get("official", [])

        # Try to find pool with matching mints (order independent)
        for pool in official:
            try:
                pool_base = pool.get("baseMint", "")
                pool_quote = pool.get("quoteMint", "")

                if (pool_base == base_mint and pool_quote == quote_mint) or (
                    pool_base == quote_mint and pool_quote == base_mint
                ):
                    return pool
            except Exception:
                continue

        return None

    async def get_price(
        self,
        base_token: str,
        quote_token: str,
        amount: float = 1.0,
    ) -> Optional[float]:
        """
        Get price for a trading pair from Raydium.

        Args:
            base_token: Base token mint address
            quote_token: Quote token mint address
            amount: Amount to price (default 1.0)

        Returns:
            Price as float or None if not available
        """
        # Update cache if needed
        current_time = asyncio.get_event_loop().time()
        if current_time - self._last_update > 60:  # Refresh every 60 seconds
            await self.update_liquidity_cache()

        pool = self._find_pool(base_token, quote_token)
        if not pool:
            return None

        try:
            # Calculate price from pool data
            # This is a simplified calculation
            pool_price = pool.get("price", 0)
            if pool_price:
                # Adjust based on token order
                pool_base = pool.get("baseMint", "")
                pool_quote = pool.get("quoteMint", "")

                if pool_base == base_token:
                    return pool_price * amount
                else:
                    if pool_price != 0:
                        return (1 / pool_price) * amount
            return None
        except Exception:
            return None

    async def get_pool_info(
        self,
        base_token: str,
        quote_token: str,
    ) -> Optional[dict]:
        """
        Get detailed pool information.

        Args:
            base_token: Base token mint address
            quote_token: Quote token mint address

        Returns:
            Pool information or None
        """
        pool = self._find_pool(base_token, quote_token)
        return pool

    async def get_liquidity(
        self,
        base_token: str,
        quote_token: str,
    ) -> Optional[float]:
        """
        Get pool liquidity.

        Args:
            base_token: Base token mint address
            quote_token: Quote token mint address

        Returns:
            Liquidity value or None
        """
        pool = await self.get_pool_info(base_token, quote_token)
        if pool:
            return pool.get("liquidity", 0)
        return None

    async def close(self):
        """Close the aiohttp session."""
        if self.session and not self.session.closed:
            await self.session.close()
