"""Pytest configuration and fixtures."""

import pytest
import asyncio
from unittest.mock import AsyncMock, MagicMock


@pytest.fixture
def event_loop():
    """Create an instance of the default event loop for each test case."""
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture
def mock_async_client():
    """Mock Solana RPC client."""
    client = AsyncMock()
    client.get_balance = AsyncMock(return_value=MagicMock(value=1_000_000_000))
    client.get_health = AsyncMock(return_value=MagicMock(value="ok"))
    client.get_slot = AsyncMock(return_value=MagicMock(value=123456))
    return client


@pytest.fixture
def mock_aiohttp_session():
    """Mock aiohttp session."""
    session = AsyncMock()
    session.get = AsyncMock()
    session.post = AsyncMock()
    session.close = AsyncMock()
    return session
