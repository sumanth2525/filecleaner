"""
Logging configuration for File Organizer Agent
"""

import sys
from pathlib import Path
from loguru import logger
from src.config import config

# Remove default logger
logger.remove()

# Console logger with colors
logger.add(
    sys.stderr,
    format="<green>{time:YYYY-MM-DD HH:mm:ss}</green> | <level>{level: <8}</level> | <cyan>{name}</cyan>:<cyan>{function}</cyan> - <level>{message}</level>",
    level=config.LOG_LEVEL,
    colorize=True,
)

# File logger
log_file = config.LOGS_PATH / "file_organizer_{time:YYYY-MM-DD}.log"
logger.add(
    log_file,
    format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function} - {message}",
    level="DEBUG",
    rotation="00:00",  # Rotate at midnight
    retention="30 days",  # Keep logs for 30 days
    compression="zip",  # Compress old logs
)

# Error logger (separate file for errors)
error_log_file = config.LOGS_PATH / "errors_{time:YYYY-MM-DD}.log"
logger.add(
    error_log_file,
    format="{time:YYYY-MM-DD HH:mm:ss} | {level: <8} | {name}:{function} - {message}",
    level="ERROR",
    rotation="00:00",
    retention="90 days",
    compression="zip",
)


def get_logger(name: str):
    """Get a logger with a specific name"""
    return logger.bind(name=name)


# Export logger
__all__ = ['logger', 'get_logger']

