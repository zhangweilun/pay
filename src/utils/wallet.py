"""Solana wallet management."""

from typing import Optional
from solders.keypair import Keypair
from solders.pubkey import Pubkey
from solana.rpc.async_api import AsyncClient
from solana.rpc.commitment import Commitment
from src.config.settings import SolanaConfig


class SolanaWallet:
    """Solana wallet management class."""

    def __init__(self, private_key: str, config: SolanaConfig):
        """
        Initialize wallet with private key and configuration.

        Args:
            private_key: Hex encoded private key
            config: Solana configuration
        """
        self.private_key = private_key
        self.config = config
        self.keypair: Keypair = self._create_keypair_from_bytes()
        self.client: AsyncClient = AsyncClient(
            config.rpc_url,
            commitment=Commitment(config.commitment),
        )

    def _create_keypair_from_bytes(self) -> Keypair:
        """
        Create Keypair from private key bytes.

        Returns:
            Keypair instance

        Raises:
            ValueError: If private key is invalid
        """
        try:
            # Remove '0x' prefix if present
            clean_key = self.private_key.lower().replace("0x", "")

            # Convert hex string to bytes
            key_bytes = bytes.fromhex(clean_key)

            # Validate key length (64 bytes for secret key)
            if len(key_bytes) != 64:
                raise ValueError(
                    f"Invalid private key length: {len(key_bytes)} bytes (expected 64)"
                )

            return Keypair.from_bytes(key_bytes[:64])
        except ValueError as e:
            raise ValueError(f"Invalid private key: {e}")

    @property
    def pubkey(self) -> Pubkey:
        """Get wallet public key."""
        return self.keypair.pubkey()

    @property
    def address(self) -> str:
        """Get wallet address as string."""
        return str(self.pubkey)

    async def get_balance(self) -> float:
        """
        Get SOL balance of the wallet.

        Returns:
            Balance in SOL (lamports converted to SOL)
        """
        try:
            response = await self.client.get_balance(self.pubkey)
            balance_lamports = response.value
            return balance_lamports / 1e9  # Convert lamports to SOL
        except Exception as e:
            raise RuntimeError(f"Failed to get balance: {e}")

    async def is_connected(self) -> bool:
        """
        Check if connected to Solana RPC.

        Returns:
            True if connected, False otherwise
        """
        try:
            response = await self.client.get_health()
            return response.value == "ok"
        except Exception:
            return False

    async def get_token_balance(self, token_mint: str) -> float:
        """
        Get token balance for a specific token.

        Args:
            token_mint: Token mint address

        Returns:
            Token balance
        """
        try:
            from solders.token::2022::spl_token as spl_token
            from solana.rpc.types import TokenAccountOpts

            token_accounts = await self.client.get_token_accounts_by_owner(
                self.pubkey,
                TokenAccountOpts(mint=Pubkey.from_string(token_mint)),
            )

            if token_accounts.value:
                # Sum up balances from all token accounts
                total_balance = 0
                for account in token_accounts.value:
                    account_info = await self.client.get_account_info(
                        Pubkey.from_string(account.pubkey)
                    )
                    if account_info.value:
                        # Parse account data to extract balance
                        # This is a simplified version; actual implementation
                        # would properly decode the token account data
                        pass
                return total_balance
            return 0.0
        except Exception as e:
            raise RuntimeError(f"Failed to get token balance: {e}")

    async def close(self):
        """Close the RPC client connection."""
        await self.client.close()


def create_wallet_from_private_key(
    private_key: str,
    config: SolanaConfig,
) -> SolanaWallet:
    """
    Factory function to create wallet instance.

    Args:
        private_key: Hex encoded private key
        config: Solana configuration

    Returns:
        SolanaWallet instance
    """
    return SolanaWallet(private_key, config)
