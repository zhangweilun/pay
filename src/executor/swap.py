"""DEX swap execution for arbitrage."""

import asyncio
import aiohttp
from typing import Dict, Optional
from dataclasses import dataclass
from enum import Enum

from solders.keypair import Keypair
from solders.pubkey import Pubkey
from solana.rpc.async_api import AsyncClient
from solana.rpc.commitment import Commitment
from solana.transaction import Transaction


class DEX(Enum):
    """Supported DEXs."""

    RAYDIUM = "raydium"
    JUPITER = "jupiter"


@dataclass
class SwapResult:
    """Result of a swap operation."""

    success: bool
    dex: str
    transaction_id: Optional[str]
    input_amount: float
    output_amount: float
    error_message: Optional[str]


class SwapExecutor:
    """Execute swaps on different DEXs."""

    def __init__(
        self,
        client: AsyncClient,
        keypair: Keypair,
        jupiter_api_url: str = "https://quote-api.jup.ag/v6/swap",
    ):
        """
        Initialize swap executor.

        Args:
            client: Solana RPC client
            keypair: Wallet keypair
            jupiter_api_url: Jupiter swap API URL
        """
        self.client = client
        self.keypair = keypair
        self.jupiter_api_url = jupiter_api_url
        self.session: Optional[aiohttp.ClientSession] = None

    async def _get_session(self) -> aiohttp.ClientSession:
        """Get or create aiohttp session."""
        if self.session is None or self.session.closed:
            self.session = aiohttp.ClientSession()
        return self.session

    async def execute_jupiter_swap(
        self,
        input_mint: str,
        output_mint: str,
        amount: int,
        slippage_bps: int = 100,
    ) -> SwapResult:
        """
        Execute a swap on Jupiter.

        Args:
            input_mint: Input token mint address
            output_mint: Output token mint address
            amount: Amount in smallest unit (lamports)
            slippage_bps: Slippage tolerance in basis points

        Returns:
            SwapResult
        """
        session = await self._get_session()
        try:
            # Step 1: Get swap quote
            quote_url = f"{self.jupiter_api_url}/quote"
            quote_params = {
                "inputMint": input_mint,
                "outputMint": output_mint,
                "amount": str(amount),
                "slippageBps": slippage_bps,
            }

            async with session.get(quote_url, params=quote_params) as response:
                if response.status != 200:
                    return SwapResult(
                        success=False,
                        dex=DEX.JUPITER.value,
                        transaction_id=None,
                        input_amount=amount,
                        output_amount=0,
                        error_message=f"Quote failed: {response.status}",
                    )
                quote_data = await response.json()

            # Step 2: Get swap transaction
            swap_url = f"{self.jupiter_api_url}/swap"
            swap_payload = {
                "quoteResponse": quote_data,
                "userPublicKey": str(self.keypair.pubkey()),
                "wrapAndUnwrapSol": True,
            }

            async with session.post(swap_url, json=swap_payload) as response:
                if response.status != 200:
                    return SwapResult(
                        success=False,
                        dex=DEX.JUPITER.value,
                        transaction_id=None,
                        input_amount=amount,
                        output_amount=0,
                        error_message=f"Swap transaction failed: {response.status}",
                    )
                swap_data = await response.json()

            # Step 3: Deserialize and sign transaction
            from solders.transaction import VersionedTransaction
            from base64 import b64decode

            swap_transaction_b64 = swap_data.get("swapTransaction")
            if not swap_transaction_b64:
                return SwapResult(
                    success=False,
                    dex=DEX.JUPITER.value,
                    transaction_id=None,
                    input_amount=amount,
                    output_amount=0,
                    error_message="No swap transaction in response",
                )

            swap_transaction_bytes = b64decode(swap_transaction_b64)
            transaction = VersionedTransaction.from_bytes(swap_transaction_bytes)

            # Sign the transaction
            signature = self.keypair.sign_message(
                transaction.message.serialize()
            )
            signed_transaction = VersionedTransaction(
                transaction.message, [signature]
            )

            # Step 4: Send transaction
            result = await self.client.send_transaction(
                signed_transaction,
                self.keypair.pubkey(),
            )

            return SwapResult(
                success=True,
                dex=DEX.JUPITER.value,
                transaction_id=str(result.value),
                input_amount=amount,
                output_amount=int(quote_data.get("outAmount", 0)),
                error_message=None,
            )

        except Exception as e:
            return SwapResult(
                success=False,
                dex=DEX.JUPITER.value,
                transaction_id=None,
                input_amount=amount,
                output_amount=0,
                error_message=str(e),
            )

    async def execute_raydium_swap(
        self,
        input_mint: str,
        output_mint: str,
        amount: int,
        slippage_bps: int = 100,
    ) -> SwapResult:
        """
        Execute a swap on Raydium.

        Note: This is a simplified implementation. For production use,
        consider using the official Raydium SDK.

        Args:
            input_mint: Input token mint address
            output_mint: Output token mint address
            amount: Amount in smallest unit
            slippage_bps: Slippage tolerance in basis points

        Returns:
            SwapResult
        """
        try:
            # Note: Implementing Raydium swap requires more complex logic
            # including pool finding, liquidity calculation, etc.
            # For this example, we'll use Jupiter's aggregator which includes Raydium
            return await self.execute_jupiter_swap(
                input_mint, output_mint, amount, slippage_bps
            )
        except Exception as e:
            return SwapResult(
                success=False,
                dex=DEX.RAYDIUM.value,
                transaction_id=None,
                input_amount=amount,
                output_amount=0,
                error_message=str(e),
            )

    async def execute_swap(
        self,
        dex: DEX,
        input_mint: str,
        output_mint: str,
        amount: int,
        slippage_bps: int = 100,
    ) -> SwapResult:
        """
        Execute a swap on the specified DEX.

        Args:
            dex: Target DEX
            input_mint: Input token mint address
            output_mint: Output token mint address
            amount: Amount in smallest unit
            slippage_bps: Slippage tolerance in basis points

        Returns:
            SwapResult
        """
        if dex == DEX.JUPITER:
            return await self.execute_jupiter_swap(
                input_mint, output_mint, amount, slippage_bps
            )
        elif dex == DEX.RAYDIUM:
            return await self.execute_raydium_swap(
                input_mint, output_mint, amount, slippage_bps
            )
        else:
            return SwapResult(
                success=False,
                dex=dex.value,
                transaction_id=None,
                input_amount=amount,
                output_amount=0,
                error_message=f"Unsupported DEX: {dex.value}",
            )

    async def get_swap_quote(
        self,
        input_mint: str,
        output_mint: str,
        amount: int,
    ) -> Optional[Dict]:
        """
        Get swap quote without executing.

        Args:
            input_mint: Input token mint address
            output_mint: Output token mint address
            amount: Amount in smallest unit

        Returns:
            Quote data or None
        """
        session = await self._get_session()
        try:
            url = f"https://quote-api.jup.ag/v6/quote"
            params = {
                "inputMint": input_mint,
                "outputMint": output_mint,
                "amount": str(amount),
            }

            async with session.get(url, params=params) as response:
                if response.status == 200:
                    return await response.json()
                return None
        except Exception:
            return None

    async def close(self):
        """Close the aiohttp session."""
        if self.session and not self.session.closed:
            await self.session.close()
