"""Small logging helper used by the standalone galgame backend."""
from __future__ import annotations

import logging
import os

_CONFIGURED = False


def _configure() -> None:
    global _CONFIGURED
    if _CONFIGURED:
        return
    _CONFIGURED = True
    level = str(os.getenv("GALGAME_LOG_LEVEL") or "INFO").upper()
    logging.basicConfig(
        level=getattr(logging, level, logging.INFO),
        format="%(asctime)s | %(levelname)-7s | %(name)s | %(message)s",
        datefmt="%H:%M:%S",
    )


def get_logger(name: str = "galgame") -> logging.Logger:
    _configure()
    return logging.getLogger(f"galgame.{name}" if name != "galgame" else "galgame")
