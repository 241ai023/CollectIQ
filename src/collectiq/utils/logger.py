"""Lightweight standard-library logging configuration for CollectIQ."""

from __future__ import annotations

import logging
from pathlib import Path


def get_logger(name: str = "collectiq") -> logging.Logger:
    """Return a named logger without adding duplicate handlers."""
    return logging.getLogger(name)


def configure_file_logging(log_path: Path, level: int = logging.INFO) -> logging.Logger:
    """Attach a UTF-8 file handler to the root ``collectiq`` logger."""
    logger = logging.getLogger("collectiq")
    logger.setLevel(level)
    resolved = log_path.resolve()
    already_attached = any(
        isinstance(handler, logging.FileHandler)
        and Path(handler.baseFilename).resolve() == resolved
        for handler in logger.handlers
    )
    if not already_attached:
        handler = logging.FileHandler(resolved, encoding="utf-8")
        formatter = logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s")
        handler.setFormatter(formatter)
        logger.addHandler(handler)
    return logger
