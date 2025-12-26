"""Solana RPC connection management."""

from typing import Optional
from solana.rpc.async_api import AsyncClient
from solana.rpc.commitment import Commitment
from solana.rpc.types import TokenAccountOpts
from solders.pubkey import Pubkey


class SolanaConnection:
    """Manages connection to Solana RPC."""

    def __init__(
        self,
        rpc_url: str,
        ws_url: Optional[str] = None,
        commitment: str = "confirmed",
    ):
        """
        Initialize Solana connection.

        Args:
            rpc_url: RPC endpoint URL
            ws_url: WebSocket endpoint URL (optional)
            commitment: Transaction commitment level
        """
        self.rpc_url = rpc_url
        self.ws_url = ws_url
        self.commitment = Commitment(commitment)
        self.client: Optional[AsyncClient] = None

    async def connect(self) -> AsyncClient:
        """
        Establish connection to Solana RPC.

        Returns:
            AsyncClient instance
        """
        if self.client is None:
            self.client = AsyncClient(
                self.rpc_url,
                commitment=self.commitment,
            )
        return self.client

    async def disconnect(self):
        """Close connection to Solana RPC."""
        if self.client is not None:
            await self.client.close()
            self.client = None

    async def get_health(self) -> bool:
        """
        Check RPC health status.

        Returns:
            True if healthy, False otherwise
        """
        client = await self.connect()
        try:
            response = await client.get_health()
            return response.value == "ok"
        except Exception:
            return False

    async def get_balance(self, pubkey: str) -> float:
        """
        Get SOL balance for a public key.

        Args:
            pubkey: Public key address

        Returns:
            Balance in SOL
        """
        client = await self.connect()
        try:
            response = await client.get_balance(Pubkey.from_string(pubkey))
            return response.value / 1e9
        except Exception as e:
            raise RuntimeError(f"Failed to get balance: {e}")

    async def get_slot(self) -> int:
        """
        Get current slot.

        Returns:
            Current slot number
        """
        client = await self.connect()
        try:
            response = await client.get_slot()
            return response.value
        except Exception as e:
            raise RuntimeError(f"Failed to get slot: {e}")

    async def get_token_accounts(
        self,
        owner: str,
        mint: Optional[str] = None,
    ) -> list:
        """
        Get token accounts for an owner.

        Args:
            owner: Owner public key
            mint: Optional token mint address

        Returns:
            List of token accounts
        """
        client = await self.connect()
        try:
            opts = TokenAccountOpts(mint=Pubkey.from_string(mint) if mint else None)
            response = await client.get_token_accounts_by_owner(
                Pubkey.from_string(owner),
                opts,
            )
            return response.value if response.value else []
        except Exception as e:
            raise RuntimeError(f"Failed to get token accounts: {e}")

    @property
    def is_connected(self) -> bool:
        """Check if connection is active."""
        return self.client is not None
