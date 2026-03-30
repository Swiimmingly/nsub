import logging
import os
from datetime import datetime

LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO").upper()
LOG_TO_FILE = os.getenv("LOG_TO_FILE", "false").lower() == "true"


def setup_logger(name: str) -> logging.Logger:
    """
    Returns a configured logger instance.
    Logs to console always. Logs to file if LOG_TO_FILE=true in .env
    Usage: logger = setup_logger(__name__)
    """
    logger    = logging.getLogger(name)
    level     = getattr(logging, LOG_LEVEL, logging.INFO)
    logger.setLevel(level)

    if logger.handlers:
        return logger     

    formatter = logging.Formatter(
        fmt   = "[%(asctime)s] %(levelname)s %(name)s — %(message)s",
        datefmt = "%Y-%m-%d %H:%M:%S",
    )

    # Console handler — always on
    console_handler = logging.StreamHandler()
    console_handler.setFormatter(formatter)
    logger.addHandler(console_handler)

    # File handler — only if LOG_TO_FILE=true
    if LOG_TO_FILE:
        log_dir = "logs"
        os.makedirs(log_dir, exist_ok=True)
        log_file = os.path.join(log_dir, f"app_{datetime.now().strftime('%Y%m%d')}.log")
        file_handler = logging.FileHandler(log_file)
        file_handler.setFormatter(formatter)
        logger.addHandler(file_handler)

    return logger
