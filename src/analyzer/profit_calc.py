"""Profit calculation for arbitrage operations."""

from dataclasses import dataclass
from typing import Optional


@dataclass
class ArbitrageProfit:
    """Arbitrage profit calculation result."""

    gross_profit: float  # Raw price difference profit
    gas_cost: float  # Estimated gas cost
    transaction_cost: float  # Total transaction costs (fees + gas)
    net_profit: float  # Net profit after costs
    profit_percentage: float  # Profit as percentage of trade amount
    trade_amount: float  # Amount being traded
    is_profitable: bool  # Whether the arbitrage is profitable


class ProfitCalculator:
    """Calculate arbitrage profits considering all costs."""

    def __init__(
        self,
        gas_price_estimate: float = 0.000005,  # 5000 lamports
        platform_fee_rate: float = 0.0025,  # 0.25%
    ):
        """
        Initialize profit calculator.

        Args:
            gas_price_estimate: Estimated gas cost per transaction in SOL
            platform_fee_rate: Platform fee rate (e.g., 0.0025 for 0.25%)
        """
        self.gas_price_estimate = gas_price_estimate
        self.platform_fee_rate = platform_fee_rate

    def calculate_profit(
        self,
        buy_price: float,
        sell_price: float,
        trade_amount: float,
        num_transactions: int = 2,  # Typically 2: buy + sell
    ) -> ArbitrageProfit:
        """
        Calculate arbitrage profit.

        Args:
            buy_price: Price to buy at
            sell_price: Price to sell at
            trade_amount: Amount to trade
            num_transactions: Number of transactions (typically 2)

        Returns:
            ArbitrageProfit object
        """
        # Calculate gross profit from price difference
        # Gross profit = (sell_price - buy_price) * trade_amount
        gross_profit = (sell_price - buy_price) * trade_amount

        # Calculate gas cost
        gas_cost = self.gas_price_estimate * num_transactions

        # Calculate platform fees
        platform_fee = trade_amount * self.platform_fee_rate

        # Total transaction cost
        transaction_cost = gas_cost + platform_fee

        # Calculate net profit
        net_profit = gross_profit - transaction_cost

        # Calculate profit percentage
        profit_percentage = (net_profit / trade_amount) * 100 if trade_amount > 0 else 0

        return ArbitrageProfit(
            gross_profit=gross_profit,
            gas_cost=gas_cost,
            transaction_cost=transaction_cost,
            net_profit=net_profit,
            profit_percentage=profit_percentage,
            trade_amount=trade_amount,
            is_profitable=net_profit > 0,
        )

    def calculate_optimal_trade_amount(
        self,
        buy_price: float,
        sell_price: float,
        min_profit_percentage: float = 0.5,
        max_trade_amount: float = 1.0,
    ) -> float:
        """
        Calculate optimal trade amount to meet profit threshold.

        Args:
            buy_price: Price to buy at
            sell_price: Price to sell at
            min_profit_percentage: Minimum profit percentage
            max_trade_amount: Maximum allowed trade amount

        Returns:
            Optimal trade amount
        """
        # Price spread
        spread = sell_price - buy_price

        if spread <= 0:
            return 0

        # Fixed costs per transaction
        fixed_cost = self.gas_price_estimate * 2

        # Variable costs (platform fees)
        variable_cost_rate = self.platform_fee_rate

        # Calculate minimum trade amount to achieve target profit
        # We need: (spread * amount - fixed_cost - amount * variable_cost_rate) / amount >= min_profit_percentage
        # This simplifies to: spread - (fixed_cost / amount) - variable_cost_rate >= min_profit_percentage / 100
        # => amount >= fixed_cost / (spread - variable_cost_rate - min_profit_percentage / 100)

        min_profit_decimal = min_profit_percentage / 100
        denominator = spread - variable_cost_rate - min_profit_decimal

        if denominator <= 0:
            return max_trade_amount  # Trade max amount if profit is very high

        min_amount = fixed_cost / denominator

        # Clamp between 0 and max trade amount
        optimal_amount = min(max(min_amount, 0), max_trade_amount)

        return optimal_amount

    def estimate_gas_cost(
        self,
        num_instructions: int = 10,
    ) -> float:
        """
        Estimate gas cost for a transaction.

        Args:
            num_instructions: Number of instructions in transaction

        Returns:
            Estimated gas cost in SOL
        """
        # Base cost per instruction
        cost_per_instruction = 0.0000005  # 5000 lamports / 10 instructions

        return cost_per_instruction * num_instructions
