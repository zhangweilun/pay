"""Tests for profit calculation."""

import pytest
from src.analyzer.profit_calc import ProfitCalculator, ArbitrageProfit


class TestProfitCalculator:
    """Test profit calculator functionality."""

    def test_calculate_profit_with_positive_spread(self):
        """Test profit calculation with positive price spread."""
        calculator = ProfitCalculator()
        profit = calculator.calculate_profit(
            buy_price=100.0,
            sell_price=101.0,
            trade_amount=1.0,
        )

        assert profit.gross_profit > 0
        assert profit.net_profit >= 0
        assert profit.trade_amount == 1.0

    def test_calculate_profit_with_negative_spread(self):
        """Test profit calculation with negative price spread."""
        calculator = ProfitCalculator()
        profit = calculator.calculate_profit(
            buy_price=101.0,
            sell_price=100.0,
            trade_amount=1.0,
        )

        assert profit.gross_profit < 0
        assert not profit.is_profitable

    def test_calculate_optimal_trade_amount(self):
        """Test optimal trade amount calculation."""
        calculator = ProfitCalculator()
        amount = calculator.calculate_optimal_trade_amount(
            buy_price=100.0,
            sell_price=101.0,
            min_profit_percentage=0.5,
        )

        assert amount > 0
        assert amount <= 1.0  # Default max

    def test_estimate_gas_cost(self):
        """Test gas cost estimation."""
        calculator = ProfitCalculator()
        gas_cost = calculator.estimate_gas_cost(num_instructions=10)

        assert gas_cost > 0
