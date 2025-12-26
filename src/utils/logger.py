"""Logging configuration and utilities."""

import sys
from pathlib import Path
from loguru import logger as loguru_logger
from typing import Optional


# Remove default handler
loguru_logger.remove()


def get_logger(
    name: Optional[str] = None,
    log_file: str = "logs/arbitrage.log",
    level: str = "INFO",
    rotation: str = "10 MB",
    retention: int = 5,
) -> "Logger":
    """
    Get a configured logger instance.

    Args:
        name: Logger name (optional, for filtering)
        log_file: Path to log file
        level: Log level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        rotation: Log rotation configuration (e.g., "10 MB", "1 day")
        retention: Number of backup files to keep

    Returns:
        Configured logger
    """
    # Ensure log directory exists
    Path(log_file).parent.mkdir(parents=True, exist_ok=True)

    # Add console handler
    loguru_logger.add(
        sys.stdout,
        format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan>:<cyan>{line}</cyan> - <level>{message}</level>",
        level=level,
        colorize=True,
    )

    # Add file handler
    loguru_logger.add(
        log_file,
        format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function}:{line} - {message}",
        level=level,
        rotation=rotation,
        retention=retention,
        compression="zip",
        encoding="utf-8",
    )

    # Create logger with name
    if name:
        return loguru_logger.bind(name=name)
    return loguru_logger


class Logger:
    """Logger wrapper for custom logging."""

    def __init__(
        self,
        name: str,
        log_file: str = "logs/arbitrage.log",
        level: str = "INFO",
    ):
        """
        Initialize logger.

        Args:
            name: Logger name
            log_file: Path to log file
            level: Log level
        """
        self.logger = get_logger(name, log_file, level)
        self.name = name

    def debug(self, message: str, **kwargs):
        """Log debug message."""
        self.logger.debug(message, **kwargs)

    def info(self, message: str, **kwargs):
        """Log info message."""
        self.logger.info(message, **kwargs)

    def warning(self, message: str, **kwargs):
        """Log warning message."""
        self.logger.warning(message, **kwargs)

    def error(self, message: str, **kwargs):
        """Log error message."""
        self.logger.error(message, **kwargs)

    def critical(self, message: str, **kwargs):
        """Log critical message."""
        self.logger.critical(message, **kwargs)

    def exception(self, message: str, **kwargs):
        """Log exception message."""
        self.logger.exception(message, **kwargs)


# Convenience function
def setup_logging(
    log_file: str = "logs/arbitrage.log",
    level: str = "INFO",
    rotation: str = "10 MB",
    retention: int = 5,
):
    """
    Setup global logging configuration.

    Args:
        log_file: Path to log file
        level: Log level
        rotation: Log rotation configuration
        retention: Number of backup files
    """
    get_logger(
        name=None,
        log_file=log_file,
        level=level,
        rotation=rotation,
        retention=retention,
    )
