"""Solana DEX Arbitrage Bot - Main Entry Point."""

import asyncio
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.config.settings import load_settings, Settings
from src.monitor.price_monitor import PriceMonitor
from src.analyzer.arbitrage import ArbitrageAnalyzer
from src.executor.swap import SwapExecutor
from src.executor.transaction import TransactionExecutor
from src.storage.database import Database
from src.storage.models import ArbitrageOpportunityRecord, TransactionRecord, PriceRecord
from src.utils.wallet import SolanaWallet
from src.utils.logger import get_logger, setup_logging
from src.utils.risk_control import RiskController


class ArbitrageBot:
    """Main arbitrage bot class."""

    def __init__(self, settings: Settings):
        """
        Initialize arbitrage bot.

        Args:
            settings: Application settings
        """
        self.settings = settings
        self.logger = setup_logging(
            log_file=settings.logging.log_file,
            level=settings.logging.level,
            rotation=f"{settings.logging.max_file_size // 1024 // 1024} MB",
            retention=settings.logging.backup_count,
        )
        self.logger.info(f"Initializing {settings.network} arbitrage bot...")

        # Initialize components
        self.wallet: SolanaWallet | None = None
        self.price_monitor: PriceMonitor | None = None
        self.analyzer: ArbitrageAnalyzer | None = None
        self.swap_executor: SwapExecutor | None = None
        self.transaction_executor: TransactionExecutor | None = None
        self.database: Database | None = None
        self.risk_controller: RiskController | None = None

        # State
        self.is_running = False

    async def initialize(self):
        """Initialize all components."""
        try:
            # Initialize wallet
            solana_config = self.settings.get_solana_config()
            self.wallet = SolanaWallet(
                self.settings.wallet_private_key,
                solana_config,
            )

            # Check connection
            if not await self.wallet.is_connected():
                raise RuntimeError("Failed to connect to Solana RPC")

            self.logger.info(f"Wallet address: {self.wallet.address}")
            balance = await self.wallet.get_balance()
            self.logger.info(f"Wallet balance: {balance:.6f} SOL")

            # Initialize price monitor
            self.price_monitor = PriceMonitor(
                raydium_api_url=self.settings.dex.raydium_api_url,
                jupiter_api_url=self.settings.dex.jupiter_api_url,
                jupiter_swap_url=self.settings.dex.jupiter_swap_url,
            )
            await self.price_monitor.initialize()
            self.logger.info("Price monitor initialized")

            # Initialize analyzer
            self.analyzer = ArbitrageAnalyzer(
                price_monitor=self.price_monitor,
                config=self.settings.arbitrage,
            )
            self.logger.info("Arbitrage analyzer initialized")

            # Initialize swap executor
            self.swap_executor = SwapExecutor(
                client=self.wallet.client,
                keypair=self.wallet.keypair,
                jupiter_api_url=self.settings.dex.jupiter_swap_url,
            )
            self.logger.info("Swap executor initialized")

            # Initialize transaction executor
            self.transaction_executor = TransactionExecutor(
                client=self.wallet.client,
                keypair=self.wallet.keypair,
                swap_executor=self.swap_executor,
            )
            self.logger.info("Transaction executor initialized")

            # Initialize database
            self.database = Database(self.settings.database.path)
            await self.database.connect()
            self.logger.info("Database initialized")

            # Initialize risk controller
            self.risk_controller = RiskController(
                config=self.settings.arbitrage,
            )
            self.logger.info("Risk controller initialized")

            self.logger.info("Arbitrage bot initialized successfully")

        except Exception as e:
            self.logger.error(f"Failed to initialize bot: {e}")
            raise

    async def run(self):
        """Main bot loop."""
        self.is_running = True
        self.logger.info("Starting arbitrage bot loop...")

        try:
            while self.is_running:
                try:
                    # Monitor all trading pairs
                    self.logger.debug(f"Monitoring {len(self.settings.trading_pairs)} trading pairs...")

                    opportunities = await self.analyzer.analyze_all_pairs(
                        self.settings.trading_pairs,
                    )

                    if opportunities:
                        self.logger.info(f"Found {len(opportunities)} arbitrage opportunities")

                        for opportunity in opportunities:
                            # Check risk
                            risk_check = await self.risk_controller.check_opportunity(
                                opportunity,
                            )

                            if not risk_check.passed:
                                self.logger.warning(
                                    f"Opportunity rejected: {risk_check.reason} "
                                    f"(risk: {risk_check.risk_level})"
                                )
                                continue

                            # Store opportunity in database
                            opportunity_record = ArbitrageOpportunityRecord(
                                id=None,
                                pair=opportunity.pair,
                                base_token=opportunity.base_token,
                                quote_token=opportunity.quote_token,
                                buy_dex=opportunity.buy_dex,
                                sell_dex=opportunity.sell_dex,
                                buy_price=opportunity.buy_price,
                                sell_price=opportunity.sell_price,
                                price_diff=opportunity.price_diff,
                                trade_amount=opportunity.trade_amount,
                                net_profit=opportunity.profit.net_profit,
                                profit_percentage=opportunity.profit.profit_percentage,
                                confidence=opportunity.confidence,
                                timestamp=opportunity.timestamp,
                                executed=True,
                            )
                            opp_id = await self.database.insert_opportunity(opportunity_record)

                            # Execute arbitrage
                            self.logger.info(f"Executing arbitrage: {opportunity.pair}")
                            execution = await self.transaction_executor.execute_arbitrage(
                                opportunity,
                                slippage_bps=int(self.settings.arbitrage.max_slippage * 100),
                            )

                            # Record transaction
                            tx_record = TransactionRecord(
                                id=None,
                                opportunity_id=opp_id,
                                pair=opportunity.pair,
                                buy_dex=opportunity.buy_dex,
                                sell_dex=opportunity.sell_dex,
                                buy_tx_signature=execution.buy_swap_result.transaction_id,
                                sell_tx_signature=(
                                    execution.sell_swap_result.transaction_id
                                    if execution.sell_swap_result
                                    else None
                                ),
                                input_amount=execution.buy_swap_result.input_amount / 1e9,
                                output_amount=execution.sell_swap_result.output_amount / 1e9
                                if execution.sell_swap_result else 0,
                                actual_profit=execution.total_profit,
                                execution_time=execution.execution_time,
                                success=execution.success,
                                error_message=execution.error_message,
                                timestamp=execution.timestamp,
                            )
                            await self.database.insert_transaction(tx_record)

                            # Record trade in risk controller
                            self.risk_controller.record_trade(
                                success=execution.success,
                                profit=execution.total_profit,
                            )

                            if execution.success:
                                self.logger.info(
                                    f"Arbitrage successful: profit={execution.total_profit:.6f} SOL"
                                )
                            else:
                                self.logger.error(
                                    f"Arbitrage failed: {execution.error_message}"
                                )

                            # Sleep after execution
                            await asyncio.sleep(self.settings.arbitrage.price_check_interval)

                    else:
                        self.logger.debug("No arbitrage opportunities found")

                    # Sleep before next check
                    await asyncio.sleep(self.settings.arbitrage.price_check_interval)

                except Exception as e:
                    self.logger.error(f"Error in main loop: {e}")
                    await asyncio.sleep(5)  # Wait before retrying

        except KeyboardInterrupt:
            self.logger.info("Received interrupt signal, shutting down...")
            self.is_running = False
        except Exception as e:
            self.logger.error(f"Fatal error: {e}")
            self.is_running = False
        finally:
            await self.shutdown()

    async def shutdown(self):
        """Cleanup and shutdown."""
        self.logger.info("Shutting down arbitrage bot...")

        try:
            if self.wallet:
                await self.wallet.close()

            if self.price_monitor:
                await self.price_monitor.close()

            if self.swap_executor:
                await self.swap_executor.close()

            if self.database:
                await self.database.close()

            self.logger.info("Shutdown complete")

        except Exception as e:
            self.logger.error(f"Error during shutdown: {e}")


async def main():
    """Main entry point."""
    try:
        # Load settings
        settings = load_settings()

        # Create and run bot
        bot = ArbitrageBot(settings)
        await bot.initialize()
        await bot.run()

    except Exception as e:
        get_logger(__name__).critical(f"Fatal error: {e}")
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
