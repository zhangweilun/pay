"""Arbitrage opportunity detection and analysis."""

import asyncio
from typing import Dict, List, Optional
from dataclasses import dataclass, asdict

from src.monitor.price_monitor import PriceMonitor, PriceData
from src.analyzer.profit_calc import ProfitCalculator, ArbitrageProfit
from src.config.settings import TradingPair, ArbitrageConfig


@dataclass
class ArbitrageOpportunity:
    """Detected arbitrage opportunity."""

    pair: str
    base_token: str
    quote_token: str
    buy_dex: str
    sell_dex: str
    buy_price: float
    sell_price: float
    price_diff: float
    profit: ArbitrageProfit
    trade_amount: float
    confidence: float  # 0-1, confidence in the opportunity
    timestamp: str


class ArbitrageAnalyzer:
    """Analyze and detect arbitrage opportunities."""

    def __init__(
        self,
        price_monitor: PriceMonitor,
        config: ArbitrageConfig,
        profit_calculator: Optional[ProfitCalculator] = None,
    ):
        """
        Initialize arbitrage analyzer.

        Args:
            price_monitor: Price monitor instance
            config: Arbitrage configuration
            profit_calculator: Optional profit calculator
        """
        self.price_monitor = price_monitor
        self.config = config
        self.profit_calculator = profit_calculator or ProfitCalculator()
        self.opportunities: List[ArbitrageOpportunity] = []

    async def analyze_pair(self, pair: TradingPair) -> Optional[ArbitrageOpportunity]:
        """
        Analyze a single trading pair for arbitrage opportunities.

        Args:
            pair: Trading pair configuration

        Returns:
            ArbitrageOpportunity or None
        """
        try:
            # Get price data
            price_data = await self.price_monitor.get_prices(pair)

            if not price_data.raydium_price or not price_data.jupiter_price:
                return None

            # Determine direction (buy lower, sell higher)
            if price_data.jupiter_price < price_data.raydium_price:
                buy_dex = "jupiter"
                buy_price = price_data.jupiter_price
                sell_dex = "raydium"
                sell_price = price_data.raydium_price
            else:
                buy_dex = "raydium"
                buy_price = price_data.raydium_price
                sell_dex = "jupiter"
                sell_price = price_data.jupiter_price

            # Calculate price difference
            price_diff = sell_price - buy_price

            if price_diff <= 0:
                return None

            # Determine optimal trade amount
            trade_amount = self._calculate_trade_amount(
                buy_price, sell_price, price_diff
            )

            if trade_amount < self.config.min_trade_amount:
                return None

            # Calculate profit
            profit = self.profit_calculator.calculate_profit(
                buy_price, sell_price, trade_amount
            )

            # Check if profit meets threshold
            if profit.profit_percentage < self.config.min_profit_threshold:
                return None

            # Calculate confidence based on price history
            confidence = self._calculate_confidence(price_data)

            opportunity = ArbitrageOpportunity(
                pair=f"{pair.base_token_symbol}/{pair.quote_token_symbol}",
                base_token=pair.base_token,
                quote_token=pair.quote_token,
                buy_dex=buy_dex,
                sell_dex=sell_dex,
                buy_price=buy_price,
                sell_price=sell_price,
                price_diff=price_diff,
                profit=profit,
                trade_amount=trade_amount,
                confidence=confidence,
                timestamp=price_data.timestamp.isoformat(),
            )

            # Store opportunity
            self.opportunities.append(opportunity)

            # Limit history size
            if len(self.opportunities) > 500:
                self.opportunities = self.opportunities[-500:]

            return opportunity

        except Exception as e:
            raise RuntimeError(f"Failed to analyze pair {pair}: {e}")

    async def analyze_all_pairs(
        self,
        pairs: List[TradingPair],
    ) -> List[ArbitrageOpportunity]:
        """
        Analyze all trading pairs for arbitrage opportunities.

        Args:
            pairs: List of trading pairs

        Returns:
            List of found opportunities
        """
        tasks = [self.analyze_pair(pair) for pair in pairs]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        opportunities = []
        for result in results:
            if isinstance(result, Exception):
                continue
            if result is not None:
                opportunities.append(result)

        return opportunities

    def _calculate_trade_amount(
        self,
        buy_price: float,
        sell_price: float,
        price_diff: float,
    ) -> float:
        """
        Calculate optimal trade amount.

        Args:
            buy_price: Price to buy at
            sell_price: Price to sell at
            price_diff: Price difference

        Returns:
            Trade amount
        """
        # Calculate optimal amount
        optimal_amount = self.profit_calculator.calculate_optimal_trade_amount(
            buy_price,
            sell_price,
            self.config.min_profit_threshold,
            self.config.max_trade_amount,
        )

        # Respect max trade amount
        return min(optimal_amount, self.config.max_trade_amount)

    def _calculate_confidence(
        self,
        price_data: PriceData,
    ) -> float:
        """
        Calculate confidence score for the opportunity.

        Args:
            price_data: Current price data

        Returns:
            Confidence score (0-1)
        """
        # Get price history for this pair
        history = [
            p for p in self.price_monitor.price_history
            if p.base_token == price_data.base_token
            and p.quote_token == price_data.quote_token
        ]

        if len(history) < 3:
            return 0.5  # Low confidence if not enough history

        # Calculate volatility
        recent_prices = []
        for p in history[-10:]:  # Last 10 prices
            if p.raydium_price:
                recent_prices.append(p.raydium_price)

        if len(recent_prices) < 3:
            return 0.5

        # Calculate standard deviation
        import statistics
        try:
            mean = statistics.mean(recent_prices)
            stdev = statistics.stdev(recent_prices) if len(recent_prices) > 1 else 0
            volatility = stdev / mean if mean > 0 else 0

            # Higher volatility = lower confidence
            # But some volatility is needed for arbitrage
            if volatility < 0.001:
                return 0.3  # Very stable, unlikely to have arbitrage
            elif volatility < 0.01:
                return 0.7  # Good volatility
            elif volatility < 0.05:
                return 0.9  # Good opportunities
            else:
                return 0.5  # Too volatile, might be manipulation
        except Exception:
            return 0.5

    def get_best_opportunity(self) -> Optional[ArbitrageOpportunity]:
        """
        Get the best arbitrage opportunity.

        Returns:
            Best opportunity or None
        """
        if not self.opportunities:
            return None

        # Sort by net profit (descending) and confidence
        sorted_opps = sorted(
            self.opportunities,
            key=lambda x: (x.profit.net_profit, x.confidence),
            reverse=True,
        )

        return sorted_opps[0] if sorted_opps else None

    def get_opportunities_summary(self) -> Dict:
        """
        Get summary of recent opportunities.

        Returns:
            Summary dictionary
        """
        if not self.opportunities:
            return {
                "total_opportunities": 0,
                "avg_profit_percentage": 0,
                "max_profit_percentage": 0,
            }

        profits = [opp.profit.profit_percentage for opp in self.opportunities]
        import statistics
        return {
            "total_opportunities": len(self.opportunities),
            "avg_profit_percentage": statistics.mean(profits),
            "max_profit_percentage": max(profits),
        }
