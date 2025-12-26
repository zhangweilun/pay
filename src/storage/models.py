"""Data models for database storage."""

from datetime import datetime
from dataclasses import dataclass
from typing import Optional


@dataclass
class ArbitrageOpportunityRecord:
    """Database record for arbitrage opportunities."""

    id: Optional[int]
    pair: str
    base_token: str
    quote_token: str
    buy_dex: str
    sell_dex: str
    buy_price: float
    sell_price: float
    price_diff: float
    trade_amount: float
    net_profit: float
    profit_percentage: float
    confidence: float
    timestamp: datetime
    executed: bool = False


@dataclass
class TransactionRecord:
    """Database record for transactions."""

    id: Optional[int]
    opportunity_id: int
    pair: str
    buy_dex: str
    sell_dex: str
    buy_tx_signature: Optional[str]
    sell_tx_signature: Optional[str]
    input_amount: float
    output_amount: float
    actual_profit: float
    execution_time: float
    success: bool
    error_message: Optional[str]
    timestamp: datetime


@dataclass
class PriceRecord:
    """Database record for price history."""

    id: Optional[int]
    pair: str
    base_token: str
    quote_token: str
    raydium_price: Optional[float]
    jupiter_price: Optional[float]
    price_diff: Optional[float]
    timestamp: datetime
