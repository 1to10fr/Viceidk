"""The name of the Roblox game being played in Sober, for the Discord status.

Sober writes a log for each run. Its newest log is searched for the place ID
of the game that was joined, and Roblox's public asset page turns that ID into
the game's name. Every failure returns None, so the status stays as it was.
"""
from __future__ import annotations

import json
import logging
import re
import time
import urllib.request
from pathlib import Path
from typing import Optional

from . import __version__
from .runtime import actual_home_dir

log = logging.getLogger(__name__)

_TAIL_BYTES = 512 * 1024
_NAME_URL = "https://economy.roblox.com/v2/assets/{}/details"
_MISS_TTL = 60.0
# Roblox spells it several ways in its logs; the last match wins.
_PLACE_PATTERNS = (
    re.compile(r"place[_ ]?id\D{1,4}(\d{5,})", re.IGNORECASE),
    re.compile(r"\bplace\s+(\d{5,})\b", re.IGNORECASE),
    re.compile(r"/games/(\d{5,})"),
)
_names: dict[str, str] = {}
_misses: dict[str, float] = {}


def log_dir() -> Path:
    return actual_home_dir() / ".var" / "app" / "org.vinegarhq.Sober" / "data" / "sober" / "sober_logs"


def current_place_id(directory: Optional[Path] = None) -> Optional[str]:
    """The place ID last joined in Sober's newest log, or None."""
    directory = directory or log_dir()
    try:
        files = [p for p in directory.iterdir() if p.is_file()]
        newest = max(files, key=lambda p: p.stat().st_mtime)
        with open(newest, "rb") as fh:
            fh.seek(0, 2)
            fh.seek(max(0, fh.tell() - _TAIL_BYTES))
            text = fh.read().decode("utf-8", "replace")
    except (OSError, ValueError):
        return None
    best_at, best = -1, None
    for pattern in _PLACE_PATTERNS:
        for match in pattern.finditer(text):
            if match.start() > best_at:
                best_at, best = match.start(), match.group(1)
    return best


def _fetch_name(place_id: str) -> Optional[str]:
    req = urllib.request.Request(_NAME_URL.format(place_id), headers={"User-Agent": f"Vice/{__version__}"})
    with urllib.request.urlopen(req, timeout=6) as resp:
        name = json.load(resp).get("Name")
    return name.strip()[:128] if isinstance(name, str) and name.strip() else None


def place_name(place_id: str) -> Optional[str]:
    """The game's name for *place_id*. Blocking; call it off the event loop."""
    if place_id in _names:
        return _names[place_id]
    if _misses.get(place_id, 0) > time.time():
        return None
    try:
        name = _fetch_name(place_id)
    except Exception as exc:
        log.debug("Roblox name lookup for %s failed: %s", place_id, exc)
        name = None
    if name:
        _names[place_id] = name
    else:
        _misses[place_id] = time.time() + _MISS_TTL
    return name
