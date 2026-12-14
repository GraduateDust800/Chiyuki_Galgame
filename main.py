#!/usr/bin/env python3
"""Convenience launcher: ``python main.py`` (same as ``python -m galgame``)."""
from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from galgame.cli import main  # noqa: E402

if __name__ == "__main__":
    main()
