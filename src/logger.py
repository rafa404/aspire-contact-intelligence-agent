"""Central logging setup for the backend automation pipeline."""

import logging
import sys


def setup_logger(
    name: str = "contact_intelligence_agent",
    level: int = logging.INFO,
) -> logging.Logger:
    """Return a console logger with clear, compact formatting."""

    logger = logging.getLogger(name)
    logger.setLevel(level)
    logger.propagate = False

    if logger.handlers:
        return logger

    formatter = logging.Formatter("%(asctime)s | %(levelname)s | %(name)s | %(message)s")
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(level)
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    return logger
