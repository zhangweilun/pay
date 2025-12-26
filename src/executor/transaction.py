"""Transaction execution for arbitrage operations."""

import asyncio
from typing import List, Optional, Dict
from dataclasses import dataclass
from datetime import datetime

from solders.keypair import Keypair
from solders.pubkey import Pubkey
from solana.rpc.async_api import AsyncClient

from src.executor.swap import SwapExecutor, SwapResult, DEX
from src.analyzer.arbitrage import ArbitrageOpportunity
from src.utils.logger import get_logger


@dataclass
class ArbitrageExecution:
    """Result of an arbitrage execution."""

    opportunity: ArbitrageOpportunity
    buy_swap_result: SwapResult
    sell_swap_result: Optional[SwapResult]
    total_profit: float
    success: bool
    error_message: Optional[str]
    execution_time: float  # Execution time in seconds
    timestamp: datetime


class TransactionExecutor:
    """Execute arbitrage transactions."""

    def __init__(
        self,
        client: AsyncClient,
        keypair: Keypair,
        swap_executor: SwapExecutor,
    ):
        """
        Initialize transaction executor.

        Args:
            client: Solana RPC client
            keypair: Wallet keypair
            swap_executor: Swap executor instance
        """
        self.client = client
        self.keypair = keypair
        self.swap_executor = swap_executor
        self.logger = get_logger(__name__)
        self.execution_history: List[ArbitrageExecution] = []

    async def execute_arbitrage(
        self,
        opportunity: ArbitrageOpportunity,
        slippage_bps: int = 100,
    ) -> ArbitrageExecution:
        """
        Execute an arbitrage opportunity.

        Args:
            opportunity: Arbitrage opportunity to execute
            slippage_bps: Slippage tolerance in basis points

        Returns:
            ArbitrageExecution result
        """
        start_time = asyncio.get_event_loop().time()

        try:
            self.logger.info(
                f"Executing arbitrage: {opportunity.pair} "
                f"Buy {opportunity.buy_dex} @ {opportunity.buy_price}, "
                f"Sell {opportunity.sell_dex} @ {opportunity.sell_price}"
            )

            # Convert trade amount to lamports (1 SOL = 1e9 lamports)
            amount_lamports = int(opportunity.trade_amount * 1e9)

            # Determine buy and sell DEXs
            buy_dex = DEX.JUPITER if opportunity.buy_dex == "jupiter" else DEX.RAYDIUM
            sell_dex = DEX.JUPITER if opportunity.sell_dex == "jupiter" else DEX.RAYDIUM

            # Execute buy swap
            buy_result = await self.swap_executor.execute_swap(
                buy_dex,
                opportunity.quote_token,  # Buy with quote token (e.g., USDC)
                opportunity.base_token,    # Buy base token (e.g., SOL)
                amount_lamports,
                slippage_bps,
            )

            if not buy_result.success:
                self.logger.error(
                    f"Buy swap failed: {buy_result.error_message}"
                )
                return ArbitrageExecution(
                    opportunity=opportunity,
                    buy_swap_result=buy_result,
                    sell_swap_result=None,
                    total_profit=0,
                    success=False,
                    error_message=f"Buy swap failed: {buy_result.error_message}",
                    execution_time=asyncio.get_event_loop().time() - start_time,
                    timestamp=datetime.now(),
                )

            # Execute sell swap with the output from buy
            sell_result = await self.swap_executor.execute_swap(
                sell_dex,
                opportunity.base_token,    # Sell base token
                opportunity.quote_token,   # For quote token
                int(buy_result.output_amount),
                slippage_bps,
            )

            if not sell_result.success:
                self.logger.error(
                    f"Sell swap failed: {sell_result.error_message}"
                )
                # Still count partial success
                return ArbitrageExecution(
                    opportunity=opportunity,
                    buy_swap_result=buy_result,
                    sell_swap_result=sell_result,
                    total_profit=0,
                    success=False,
                    error_message=f"Sell swap failed: {sell_result.error_message}",
                    execution_time=asyncio.get_event_loop().time() - start_time,
                    timestamp=datetime.now(),
                )

            # Calculate actual profit
            total_profit = (
                sell_result.output_amount - buy_result.input_amount
            ) / 1e9  # Convert lamports to SOL

            execution_time = asyncio.get_event_loop().time() - start_time

            self.logger.info(
                f"Arbitrage executed successfully: {opportunity.pair}, "
                f"Profit: {total_profit:.6f} SOL, "
                f"Time: {execution_time:.2f}s"
            )

            result = ArbitrageExecution(
                opportunity=opportunity,
                buy_swap_result=buy_result,
                sell_swap_result=sell_result,
                total_profit=total_profit,
                success=True,
                error_message=None,
                execution_time=execution_time,
                timestamp=datetime.now(),
            )

            # Store in history
            self.execution_history.append(result)

            # Limit history size
            if len(self.execution_history) > 100:
                self.execution_history = self.execution_history[-100:]

            return result

        except Exception as e:
            self.logger.error(f"Arbitrage execution failed: {e}")
            return ArbitrageExecution(
                opportunity=opportunity,
                buy_swap_result=SwapResult(
                    success=False, dex="", transaction_id=None,
                    input_amount=0, output_amount=0, error_message=str(e)
                ),
                sell_swap_result=None,
                total_profit=0,
                success=False,
                error_message=str(e),
                execution_time=asyncio.get_event_loop().time() - start_time,
                timestamp=datetime.now(),
            )

    async def get_transaction_status(
        self,
        signature: str,
    ) -> Optional[dict]:
        """
        Get status of a transaction.

        Args:
            signature: Transaction signature

        Returns:
            Transaction status or None
        """
        try:
            result = await self.client.get_transaction(
                Pubkey.from_string(signature),
                max_supported_transaction_version=0,
            )
            if result.value:
                return {
                    "signature": signature,
                    "slot": result.value.slot,
                    "confirmations": len(result.value.meta.log_messages) if result.value.meta else 0,
                }
            return None
        except Exception:
            return None

    def get_execution_stats(self) -> dict:
        """
        Get statistics about executions.

        Returns:
            Execution statistics
        """
        if not self.execution_history:
            return {
                "total_executions": 0,
                "successful": 0,
                "failed": 0,
                "avg_profit": 0,
                "total_profit": 0,
                "avg_execution_time": 0,
            }

        successful = [e for e in self.execution_history if e.success]
        failed = [e for e in self.execution_history if not e.success]
        profits = [e.total_profit for e in successful]
        times = [e.execution_time for e in self.execution_history]

        import statistics
        return {
            "total_executions": len(self.execution_history),
            "successful": len(successful),
            "failed": len(failed),
            "success_rate": len(successful) / len(self.execution_history) * 100,
            "avg_profit": statistics.mean(profits) if profits else 0,
            "total_profit": sum(profits),
            "avg_execution_time": statistics.mean(times) if times else 0,
        }
