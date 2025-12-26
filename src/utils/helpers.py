"""Utility helper functions."""

import asyncio
from typing import Callable, Optional, TypeVar
from functools import wraps

T = TypeVar('T')


def retry_async(
    max_attempts: int = 3,
    delay: float = 1.0,
    backoff_factor: float = 2.0,
    exceptions: tuple = (Exception,),
):
    """
    Decorator to retry async functions on failure.

    Args:
        max_attempts: Maximum number of retry attempts
        delay: Initial delay between retries
        backoff_factor: Multiplier for delay after each retry
        exceptions: Tuple of exceptions to catch and retry on
    """
    def decorator(func: Callable[..., T]) -> Callable[..., T]:
        @wraps(func)
        async def wrapper(*args, **kwargs) -> T:
            attempt = 0
            current_delay = delay

            while attempt < max_attempts:
                try:
                    return await func(*args, **kwargs)
                except exceptions as e:
                    attempt += 1
                    if attempt >= max_attempts:
                        raise

                    from src.utils.logger import get_logger
                    logger = get_logger(__name__)
                    logger.warning(
                        f"Attempt {attempt}/{max_attempts} failed for {func.__name__}: {e}. "
                        f"Retrying in {current_delay}s..."
                    )
                    await asyncio.sleep(current_delay)
                    current_delay *= backoff_factor

        return wrapper
    return decorator


async def run_with_timeout(
    coro,
    timeout: float,
    default: Optional[T] = None,
):
    """
    Run coroutine with timeout, returning default value if timeout.

    Args:
        coro: Coroutine to run
        timeout: Timeout in seconds
        default: Default value to return on timeout

    Returns:
        Result of coroutine or default value
    """
    try:
        return await asyncio.wait_for(coro, timeout=timeout)
    except asyncio.TimeoutError:
        from src.utils.logger import get_logger
        logger = get_logger(__name__)
        logger.warning(f"Operation timed out after {timeout}s")
        return default


def format_sol(amount: float, decimals: int = 6) -> str:
    """
    Format SOL amount with proper decimals.

    Args:
        amount: Amount in SOL
        decimals: Number of decimal places

    Returns:
        Formatted string
    """
    return f"{amount:.{decimals}f}"


def format_percentage(value: float, decimals: int = 2) -> str:
    """
    Format percentage value.

    Args:
        value: Percentage value
        decimals: Number of decimal places

    Returns:
        Formatted string
    """
    return f"{value:.{decimals}f}%"


def safe_divide(numerator: float, denominator: float, default: float = 0.0) -> float:
    """
    Safe division with default value on division by zero.

    Args:
        numerator: Numerator value
        denominator: Denominator value
        default: Default value if denominator is zero

    Returns:
        Division result or default value
    """
    if denominator == 0:
        return default
    return numerator / denominator
