"""Database operations for arbitrage data storage."""

import aiosqlite
from typing import List, Optional
from datetime import datetime
from pathlib import Path

from src.storage.models import (
    ArbitrageOpportunityRecord,
    TransactionRecord,
    PriceRecord,
)


class Database:
    """Database manager for arbitrage bot."""

    def __init__(self, db_path: str):
        """
        Initialize database manager.

        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = db_path
        self._conn: Optional[aiosqlite.Connection] = None

    async def connect(self):
        """Connect to the database and create tables if needed."""
        # Ensure directory exists
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)

        self._conn = await aiosqlite.connect(self.db_path)

        # Create tables
        await self._create_tables()

    async def _create_tables(self):
        """Create database tables if they don't exist."""

        # Opportunities table
        await self._conn.execute("""
            CREATE TABLE IF NOT EXISTS opportunities (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                pair TEXT NOT NULL,
                base_token TEXT NOT NULL,
                quote_token TEXT NOT NULL,
                buy_dex TEXT NOT NULL,
                sell_dex TEXT NOT NULL,
                buy_price REAL NOT NULL,
                sell_price REAL NOT NULL,
                price_diff REAL NOT NULL,
                trade_amount REAL NOT NULL,
                net_profit REAL NOT NULL,
                profit_percentage REAL NOT NULL,
                confidence REAL NOT NULL,
                timestamp DATETIME NOT NULL,
                executed BOOLEAN DEFAULT 0
            )
        """)

        # Transactions table
        await self._conn.execute("""
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                opportunity_id INTEGER NOT NULL,
                pair TEXT NOT NULL,
                buy_dex TEXT NOT NULL,
                sell_dex TEXT NOT NULL,
                buy_tx_signature TEXT,
                sell_tx_signature TEXT,
                input_amount REAL NOT NULL,
                output_amount REAL NOT NULL,
                actual_profit REAL NOT NULL,
                execution_time REAL NOT NULL,
                success BOOLEAN NOT NULL,
                error_message TEXT,
                timestamp DATETIME NOT NULL,
                FOREIGN KEY (opportunity_id) REFERENCES opportunities(id)
            )
        """)

        # Prices table
        await self._conn.execute("""
            CREATE TABLE IF NOT EXISTS prices (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                pair TEXT NOT NULL,
                base_token TEXT NOT NULL,
                quote_token TEXT NOT NULL,
                raydium_price REAL,
                jupiter_price REAL,
                price_diff REAL,
                timestamp DATETIME NOT NULL
            )
        """)

        # Create indexes for better query performance
        await self._conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_opportunities_timestamp
            ON opportunities(timestamp)
        """)

        await self._conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_transactions_timestamp
            ON transactions(timestamp)
        """)

        await self._conn.execute("""
            CREATE INDEX IF NOT EXISTS idx_prices_timestamp
            ON prices(timestamp)
        """)

        await self._conn.commit()

    async def insert_opportunity(
        self,
        opportunity: ArbitrageOpportunityRecord,
    ) -> int:
        """
        Insert an arbitrage opportunity record.

        Args:
            opportunity: Opportunity record to insert

        Returns:
            Inserted record ID
        """
        await self._conn.execute("""
            INSERT INTO opportunities (
                pair, base_token, quote_token, buy_dex, sell_dex,
                buy_price, sell_price, price_diff, trade_amount,
                net_profit, profit_percentage, confidence, timestamp, executed
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            opportunity.pair,
            opportunity.base_token,
            opportunity.quote_token,
            opportunity.buy_dex,
            opportunity.sell_dex,
            opportunity.buy_price,
            opportunity.sell_price,
            opportunity.price_diff,
            opportunity.trade_amount,
            opportunity.net_profit,
            opportunity.profit_percentage,
            opportunity.confidence,
            opportunity.timestamp,
            opportunity.executed,
        ))

        await self._conn.commit()
        return self._conn.lastrowid

    async def insert_transaction(
        self,
        transaction: TransactionRecord,
    ) -> int:
        """
        Insert a transaction record.

        Args:
            transaction: Transaction record to insert

        Returns:
            Inserted record ID
        """
        await self._conn.execute("""
            INSERT INTO transactions (
                opportunity_id, pair, buy_dex, sell_dex,
                buy_tx_signature, sell_tx_signature, input_amount,
                output_amount, actual_profit, execution_time,
                success, error_message, timestamp
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            transaction.opportunity_id,
            transaction.pair,
            transaction.buy_dex,
            transaction.sell_dex,
            transaction.buy_tx_signature,
            transaction.sell_tx_signature,
            transaction.input_amount,
            transaction.output_amount,
            transaction.actual_profit,
            transaction.execution_time,
            transaction.success,
            transaction.error_message,
            transaction.timestamp,
        ))

        await self._conn.commit()
        return self._conn.lastrowid

    async def insert_price(self, price: PriceRecord) -> int:
        """
        Insert a price record.

        Args:
            price: Price record to insert

        Returns:
            Inserted record ID
        """
        await self._conn.execute("""
            INSERT INTO prices (
                pair, base_token, quote_token,
                raydium_price, jupiter_price, price_diff, timestamp
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (
            price.pair,
            price.base_token,
            price.quote_token,
            price.raydium_price,
            price.jupiter_price,
            price.price_diff,
            price.timestamp,
        ))

        await self._conn.commit()
        return self._conn.lastrowid

    async def get_opportunities(
        self,
        limit: int = 100,
        executed_only: bool = False,
    ) -> List[ArbitrageOpportunityRecord]:
        """
        Get arbitrage opportunities from database.

        Args:
            limit: Maximum number of records to return
            executed_only: Whether to only return executed opportunities

        Returns:
            List of opportunity records
        """
        query = "SELECT * FROM opportunities"
        if executed_only:
            query += " WHERE executed = 1"
        query += " ORDER BY timestamp DESC LIMIT ?"

        cursor = await self._conn.execute(query, (limit,))
        rows = await cursor.fetchall()

        return [
            ArbitrageOpportunityRecord(
                id=row[0],
                pair=row[1],
                base_token=row[2],
                quote_token=row[3],
                buy_dex=row[4],
                sell_dex=row[5],
                buy_price=row[6],
                sell_price=row[7],
                price_diff=row[8],
                trade_amount=row[9],
                net_profit=row[10],
                profit_percentage=row[11],
                confidence=row[12],
                timestamp=datetime.fromisoformat(row[13]),
                executed=bool(row[14]),
            )
            for row in rows
        ]

    async def get_transactions(
        self,
        limit: int = 100,
        successful_only: bool = False,
    ) -> List[TransactionRecord]:
        """
        Get transactions from database.

        Args:
            limit: Maximum number of records to return
            successful_only: Whether to only return successful transactions

        Returns:
            List of transaction records
        """
        query = "SELECT * FROM transactions"
        if successful_only:
            query += " WHERE success = 1"
        query += " ORDER BY timestamp DESC LIMIT ?"

        cursor = await self._conn.execute(query, (limit,))
        rows = await cursor.fetchall()

        return [
            TransactionRecord(
                id=row[0],
                opportunity_id=row[1],
                pair=row[2],
                buy_dex=row[3],
                sell_dex=row[4],
                buy_tx_signature=row[5],
                sell_tx_signature=row[6],
                input_amount=row[7],
                output_amount=row[8],
                actual_profit=row[9],
                execution_time=row[10],
                success=bool(row[11]),
                error_message=row[12],
                timestamp=datetime.fromisoformat(row[13]),
            )
            for row in rows
        ]

    async def get_statistics(self) -> dict:
        """
        Get statistics from the database.

        Returns:
            Dictionary with statistics
        """
        stats = {}

        # Total opportunities
        cursor = await self._conn.execute("SELECT COUNT(*) FROM opportunities")
        stats["total_opportunities"] = (await cursor.fetchone())[0]

        # Executed opportunities
        cursor = await self._conn.execute(
            "SELECT COUNT(*) FROM opportunities WHERE executed = 1"
        )
        stats["executed_opportunities"] = (await cursor.fetchone())[0]

        # Total transactions
        cursor = await self._conn.execute("SELECT COUNT(*) FROM transactions")
        stats["total_transactions"] = (await cursor.fetchone())[0]

        # Successful transactions
        cursor = await self._conn.execute(
            "SELECT COUNT(*) FROM transactions WHERE success = 1"
        )
        stats["successful_transactions"] = (await cursor.fetchone())[0]

        # Total profit
        cursor = await self._conn.execute(
            "SELECT SUM(actual_profit) FROM transactions WHERE success = 1"
        )
        result = await cursor.fetchone()
        stats["total_profit"] = result[0] if result[0] else 0

        # Average profit
        cursor = await self._conn.execute(
            "SELECT AVG(actual_profit) FROM transactions WHERE success = 1"
        )
        result = await cursor.fetchone()
        stats["avg_profit"] = result[0] if result[0] else 0

        return stats

    async def close(self):
        """Close database connection."""
        if self._conn:
            await self._conn.close()
            self._conn = None
