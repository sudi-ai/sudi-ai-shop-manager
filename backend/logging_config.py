"""Central application logging configuration."""

import logging
from logging.handlers import RotatingFileHandler

from .config import LOG_LEVEL, LOGS


def configure_logging():
    LOGS.mkdir(exist_ok=True)
    logger = logging.getLogger("sudi")
    if logger.handlers:
        return logger
    logger.setLevel(getattr(logging, LOG_LEVEL, logging.INFO))
    formatter = logging.Formatter("%(asctime)s %(levelname)s %(name)s %(message)s")
    for filename in ("app.log", "ai.log", "error.log", "operations.log", "tasks.log"):
        handler = RotatingFileHandler(LOGS / filename, maxBytes=2_000_000, backupCount=3, encoding="utf-8")
        handler.setFormatter(formatter)
        if filename == "error.log":
            handler.setLevel(logging.ERROR)
        logger.addHandler(handler)
    return logger


logger = configure_logging()
