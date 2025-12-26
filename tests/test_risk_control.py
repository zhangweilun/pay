"""Tests for risk control."""

import pytest
from datetime import datetime
from src.utils.risk_control import RiskController, RiskCheckResult
from src.analyzer.arbitrage import ArbitrageOpportunity
from src.analyzer.profit_calc import ArbitrageProfit


class TestRiskController:
    """Test risk controller functionality."""

    @pytest.fixture
    def mock_opportunity(self):
        """Create a mock arbitrage opportunity."""
        profit = ArbitrageProfit(
            gross_profit=0.01,
            gas_cost=0.000005,
            transaction_cost=0.00001,
            net_profit=0.00999,
            profit_percentage=1.0,
            trade_amount=1.0,
            is_profitable=True,
        )

        return ArbitrageOpportunity(
            pair="SOL/USDC",
            base_token="So11111111111111111111111111111111111111112",
            quote_token="EPjFWdd5AufqSSqeM2qN1xzybapC8G4wEGGkZwyTDt1v",
            buy_dex="jupiter",
            sell_dex="raydium",
            buy_price=100.0,
            sell_price=101.0,
            price_diff=1.0,
            profit=profit,
            trade_amount=1.0,
            confidence=0.8,
            timestamp=datetime.now().isoformat(),
        )

    def test_valid_opportunity_passes(self, mock_opportunity):
        """Test that a valid opportunity passes risk checks."""
        from src.config.settings import ArbitrageConfig

        config = ArbitrageConfig()
        controller = RiskController(config)

        result = controller.check_opportunity(mock_opportunity)

        assert result.passed is True
        assert result.reason is None

    def test_low_profit_fails(self, mock_opportunity):
        """Test that low profit opportunities are rejected."""
        from src.config.settings import ArbitrageConfig

        config = ArbitrageConfig(min_profit_threshold=2.0)
        controller = RiskController(config)

        result = controller.check_opportunity(mock_opportunity)

        assert result.passed is False
        assert "Profit" in result.reason

    def test_large_trade_amount_fails(self, mock_opportunity):
        """Test that large trade amounts are rejected."""
        from src.config.settings import ArbitrageConfig

        config = ArbitrageConfig(max_trade_amount=0.5)
        controller = RiskController(config)

        result = controller.check_opportunity(mock_opportunity)

        assert result.passed is False
        assert "exceeds maximum" in result.reason

    def test_record_trade_updates_stats(self):
        """Test that recording trade updates statistics."""
        from src.config.settings import ArbitrageConfig

        config = ArbitrageConfig()
        controller = RiskController(config)

        controller.record_trade(success=True, profit=0.01)
        stats = controller.get_daily_stats()

        assert stats["trade_count"] == 1
        assert stats["profit_loss"] == 0.01
        assert stats["consecutive_failures"] == 0

    def test_consecutive_failures(self):
        """Test consecutive failure tracking."""
        from src.config.settings import ArbitrageConfig

        config = ArbitrageConfig()
        controller = RiskController(config)

        controller.record_trade(success=False, profit=-0.001)
        controller.record_trade(success=False, profit=-0.001)

        stats = controller.get_daily_stats()
        assert stats["consecutive_failures"] == 2
