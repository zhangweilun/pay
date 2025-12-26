"""Jupiter DEX price monitoring."""

import asyncio
import aiohttp
from typing import Dict, Optional, List
from dataclasses import dataclass


@dataclass
class JupiterPriceData:
    """Jupiter price data."""

    token: str
    price: float
    timestamp: float


class JupiterMonitor:
    """Monitor prices from Jupiter DEX."""

    def __init__(self, api_url: str, swap_url: str):
        """
        Initialize Jupiter monitor.

        Args:
            api_url: Jupiter price API endpoint
            swap_url: Jupiter swap quote API endpoint
        """
        self.api_url = api_url
        self.swap_url = swap_url
        self.session: Optional[aiohttp.ClientSession] = None
        self._price_cache: Dict[str, float] = {}
        self._last_update = 0

    async def _get_session(self) -> aiohttp.ClientSession:
        """Get or create aiohttp session."""
        if self.session is None or self.session.closed:
            self.session = aiohttp.ClientSession()
        return self.session

    async def fetch_prices(
        self,
        token_mints: List[str],
    ) -> Dict[str, float]:
        """
        Fetch prices for multiple tokens from Jupiter.

        Args:
            token_mints: List of token mint addresses

        Returns:
            Dictionary mapping token mint to price
        """
        session = await self._get_session()
        try:
            # Build API URL with token IDs
            tokens_param = ",".join(token_mints)
            url = f"{self.api_url}?ids={tokens_param}"

            async with session.get(url, timeout=aiohttp.ClientTimeout(total=10)) as response:
                if response.status == 200:
                    data = await response.json()
                    return data.get("data", {})
                raise RuntimeError(f"Jupiter API error: {response.status}")
        except Exception as e:
            raise RuntimeError(f"Failed to fetch Jupiter prices: {e}")

    async def get_price(
        self,
        token_mint: str,
    ) -> Optional[float]:
        """
        Get price for a single token from Jupiter.

        Args:
            token_mint: Token mint address

        Returns:
            Token price in USD or None if not available
        """
        try:
            prices = await self.fetch_prices([token_mint])
            return prices.get(token_mint)
        except Exception:
            return None

    async def get_swap_quote(
        self,
        input_mint: str,
        output_mint: str,
        amount: int,
        slippage_bps: int = 100,  # 1% = 100 basis points
    ) -> Optional[dict]:
        """
        Get swap quote from Jupiter.

        Args:
            input_mint: Input token mint address
            output_mint: Output token mint address
            amount: Amount in smallest unit (lamports)
            slippage_bps: Slippage tolerance in basis points

        Returns:
            Swap quote data or None
        """
        session = await self._get_session()
        try:
            url = f"{self.swap_url}?inputMint={input_mint}&outputMint={output_mint}"
            url += f"&amount={amount}&slippageBps={slippage_bps}"

            async with session.get(url, timeout=aiohttp.ClientTimeout(total=15)) as response:
                if response.status == 200:
                    return await response.json()
                raise RuntimeError(f"Jupiter swap API error: {response.status}")
        except Exception as e:
            raise RuntimeError(f"Failed to get swap quote: {e}")

    async def get_price_difference(
        self,
        base_token: str,
        quote_token: str,
        amount: int,
    ) -> Optional[dict]:
        """
        Calculate price difference between two directions.

        Args:
            base_token: Base token mint address
            quote_token: Quote token mint address
            amount: Amount in smallest unit

        Returns:
            Dictionary with price difference data
        """
        try:
            # Get quote for base -> quote
            quote_1 = await self.get_swap_quote(base_token, quote_token, amount)
            if not quote_1:
                return None

            # Get quote for quote -> base
            quote_2 = await self.get_swap_quote(quote_token, base_token, amount)
            if not quote_2:
                return None

            output_amount_1 = int(quote_1.get("outAmount", 0))
            output_amount_2 = int(quote_2.get("outAmount", 0))

            # Calculate effective prices
            price_1 = output_amount_1 / amount if amount > 0 else 0
            price_2 = amount / output_amount_2 if output_amount_2 > 0 else 0

            # Calculate arbitrage opportunity
            # If price_1 * price_2 > 1, there's arbitrage
            price_product = price_1 * price_2
            profit_percentage = (price_product - 1) * 100 if price_product > 0 else 0

            return {
                "price_base_to_quote": price_1,
                "price_quote_to_base": price_2,
                "output_amount_base_to_quote": output_amount_1,
                "output_amount_quote_to_base": output_amount_2,
                "price_product": price_product,
                "profit_percentage": profit_percentage,
                "has_arbitrage": profit_percentage > 0,
            }
        except Exception as e:
            raise RuntimeError(f"Failed to calculate price difference: {e}")

    async def close(self):
        """Close the aiohttp session."""
        if self.session and not self.session.closed:
            await self.session.close()
