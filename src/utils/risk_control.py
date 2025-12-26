"""Risk control mechanisms for arbitrage operations."""

from typing import Optional
from dataclasses import dataclass
from datetime import datetime, timedelta

from src.config.settings import ArbitrageConfig
from src.analyzer.arbitrage import ArbitrageOpportunity


@dataclass
class RiskCheckResult:
    """Result of a risk check."""

    passed: bool
    reason: Optional[str]
    risk_level: str  # low, medium, high, critical


class RiskController:
    """Risk control manager for arbitrage operations."""

    def __init__(
        self,
        config: ArbitrageConfig,
        max_daily_trades: int = 100,
        max_loss_per_day: float = 0.5,  # SOL
        cooldown_period: int = 60,  # seconds between trades
    ):
        """
        Initialize risk controller.

        Args:
            config: Arbitrage configuration
            max_daily_trades: Maximum number of trades per day
            max_loss_per_day: Maximum acceptable loss per day in SOL
            cooldown_period: Minimum time between trades in seconds
        """
        self.config = config
        self.max_daily_trades = max_daily_trades
        self.max_loss_per_day = max_loss_per_day
        self.cooldown_period = cooldown_period

        # Tracking variables
        self.daily_trade_count = 0
        self.daily_profit_loss = 0.0
        self.last_trade_time: Optional[datetime] = None
        self.consecutive_failures = 0
        self.max_consecutive_failures = 5

    async def check_opportunity(
        self,
        opportunity: ArbitrageOpportunity,
    ) -> RiskCheckResult:
        """
        Check if an arbitrage opportunity meets risk criteria.

        Args:
            opportunity: Arbitrage opportunity to check

        Returns:
            RiskCheckResult
        """
        # Check profit threshold
        if opportunity.profit.profit_percentage < self.config.min_profit_threshold:
            return RiskCheckResult(
                passed=False,
                reason=f"Profit {opportunity.profit.profit_percentage:.2f}% "
                       f"below threshold {self.config.min_profit_threshold}%",
                risk_level="medium",
            )

        # Check trade amount
        if opportunity.trade_amount > self.config.max_trade_amount:
            return RiskCheckResult(
                passed=False,
                reason=f"Trade amount {opportunity.trade_amount:.4f} SOL "
                       f"exceeds maximum {self.config.max_trade_amount:.4f} SOL",
                risk_level="high",
            )

        if opportunity.trade_amount < self.config.min_trade_amount:
            return RiskCheckResult(
                passed=False,
                reason=f"Trade amount {opportunity.trade_amount:.4f} SOL "
                       f"below minimum {self.config.min_trade_amount:.4f} SOL",
                risk_level="medium",
            )

        # Check confidence
        if opportunity.confidence < 0.3:
            return RiskCheckResult(
                passed=False,
                reason=f"Low confidence score: {opportunity.confidence:.2f}",
                risk_level="high",
            )

        # Check daily trade limit
        if self.daily_trade_count >= self.max_daily_trades:
            return RiskCheckResult(
                passed=False,
                reason=f"Daily trade limit reached: {self.daily_trade_count}/{self.max_daily_trades}",
                risk_level="critical",
            )

        # Check consecutive failures
        if self.consecutive_failures >= self.max_consecutive_failures:
            return RiskCheckResult(
                passed=False,
                reason=f"Too many consecutive failures: {self.consecutive_failures}",
                risk_level="critical",
            )

        # Check cooldown period
        if self.last_trade_time:
            time_since_last = datetime.now() - self.last_trade_time
            if time_since_last.total_seconds() < self.cooldown_period:
                remaining = self.cooldown_period - time_since_last.total_seconds()
                return RiskCheckResult(
                    passed=False,
                    reason=f"Cooldown period active: {remaining:.1f}s remaining",
                    risk_level="low",
                )

        # Check price difference (extreme differences might indicate manipulation)
        price_diff_pct = (
            opportunity.price_diff / opportunity.buy_price * 100
            if opportunity.buy_price > 0 else 0
        )

        if price_diff_pct > 10:  # More than 10% difference
            return RiskCheckResult(
                passed=False,
                reason=f"Price difference too high: {price_diff_pct:.2f}%",
                risk_level="high",
            )

        # Check slippage
        if self.config.max_slippage < 1:
            return RiskCheckResult(
                passed=False,
                reason=f"Max slippage too low: {self.config.max_slippage}%",
                risk_level="medium",
            )

        # All checks passed
        risk_level = self._calculate_risk_level(opportunity)
        return RiskCheckResult(
            passed=True,
            reason=None,
            risk_level=risk_level,
        )

    def _calculate_risk_level(self, opportunity: ArbitrageOpportunity) -> str:
        """
        Calculate risk level based on opportunity parameters.

        Args:
            opportunity: Arbitrage opportunity

        Returns:
            Risk level: low, medium, high, or critical
        """
        # Consider multiple factors
        factors = []

        # Profit percentage
        profit = opportunity.profit.profit_percentage
        if profit > 2:
            factors.append("high")  # High profit might indicate manipulation
        elif profit > 1:
            factors.append("medium")
        else:
            factors.append("low")

        # Confidence
        if opportunity.confidence < 0.5:
            factors.append("high")
        elif opportunity.confidence < 0.7:
            factors.append("medium")
        else:
            factors.append("low")

        # Trade amount
        amount_ratio = opportunity.trade_amount / self.config.max_trade_amount
        if amount_ratio > 0.8:
            factors.append("high")
        elif amount_ratio > 0.5:
            factors.append("medium")
        else:
            factors.append("low")

        # Determine overall risk
        if any(f == "high" for f in factors):
            return "high"
        elif any(f == "medium" for f in factors):
            return "medium"
        else:
            return "low"

    def record_trade(
        self,
        success: bool,
        profit: float,
    ):
        """
        Record a trade result.

        Args:
            success: Whether the trade was successful
            profit: Profit/loss from the trade
        """
        self.last_trade_time = datetime.now()

        if success:
            self.daily_trade_count += 1
            self.daily_profit_loss += profit
            self.consecutive_failures = 0
        else:
            self.consecutive_failures += 1
            self.daily_profit_loss += profit  # Will be negative

    def reset_daily_stats(self):
        """Reset daily statistics (call at start of each day)."""
        self.daily_trade_count = 0
        self.daily_profit_loss = 0.0
        self.consecutive_failures = 0

    def get_daily_stats(self) -> dict:
        """
        Get daily statistics.

        Returns:
            Dictionary with daily stats
        """
        return {
            "trade_count": self.daily_trade_count,
            "profit_loss": self.daily_profit_loss,
            "consecutive_failures": self.consecutive_failures,
            "last_trade_time": self.last_trade_time,
        }
