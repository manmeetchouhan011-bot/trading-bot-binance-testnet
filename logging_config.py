"""
Centralized logging configuration.

- Logs to both console (INFO+) and a rotating log file (DEBUG+).
- All API requests, responses, and errors flow through the "trading_bot" logger.
"""

import logging
import os
from logging.handlers import RotatingFileHandler

LOG_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "logs")
LOG_FILE = os.path.join(LOG_DIR, "trading_bot.log")

_LOGGER_NAME = "trading_bot"
_configured = False


def setup_logging(log_level: str = "INFO") -> logging.Logger:
    """
    Configure and return the shared application logger.
    Safe to call multiple times; configuration is applied only once.
    """
    global _configured
    logger = logging.getLogger(_LOGGER_NAME)

    if _configured:
        return logger

    os.makedirs(LOG_DIR, exist_ok=True)

    logger.setLevel(logging.DEBUG)
    logger.propagate = False

    fmt = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # Rotating file handler: keeps full detail (DEBUG+) for audit/debugging.
    file_handler = RotatingFileHandler(
        LOG_FILE, maxBytes=2_000_000, backupCount=5, encoding="utf-8"
    )
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(fmt)

    # Console handler: only what the user needs to see (per configured level).
    console_handler = logging.StreamHandler()
    console_handler.setLevel(getattr(logging, log_level.upper(), logging.INFO))
    console_handler.setFormatter(fmt)

    logger.addHandler(file_handler)
    logger.addHandler(console_handler)

    _configured = True
    return logger


def get_logger() -> logging.Logger:
    """Return the shared logger, configuring it with defaults if needed."""
    return setup_logging()
