"""Keyboard visualiser: which keys it shows, and the keys kept beside clips.

Only the keys on the panel are ever recorded (see effective_hidden). A chat
message typed mid-game cannot be read back out of a clip's sidecar, because
the letters it would need were never stored (#209). The custom view puts the
whole keyboard to choose from, and records just the keys picked.
"""

from __future__ import annotations

import json
import logging
import os
import time
from collections import deque
from pathlib import Path
from typing import Iterable, Optional

from .runtime import actual_home_dir

log = logging.getLogger(__name__)

KEYS_DIR = actual_home_dir() / ".local" / "share" / "vice" / "keys"

# Rows of (key id, label, width in key units). None is a gap. Every row is
# 5.5 units wide.
LAYOUT: list[list[tuple[Optional[str], str, float]]] = [
    [(None, "", 0.5), ("1", "1", 1), ("2", "2", 1), ("3", "3", 1), ("4", "4", 1), ("5", "5", 1)],
    [("TAB", "Tab", 1.5), ("Q", "Q", 1), ("W", "W", 1), ("E", "E", 1), ("R", "R", 1)],
    [("SHIFT", "Shift", 1.5), ("A", "A", 1), ("S", "S", 1), ("D", "D", 1), ("F", "F", 1)],
    [("CTRL", "Ctrl", 1.5), ("SPACE", "", 4)],
]



def _letters(chars: str) -> list[tuple[Optional[str], str, float]]:
    return [(c, c, 1) for c in chars]


def _symbols(*pairs: tuple[str, str]) -> list[tuple[Optional[str], str, float]]:
    return [(key, label, 1) for key, label in pairs]


# The whole keyboard, for the custom view to pick from. The main block is 15
# units wide, as on a real keyboard, with the arrow keys beside it. Left and
# right modifiers share an id, so both light up together.
FULL_LAYOUT: list[list[tuple[Optional[str], str, float]]] = [
    [("ESC", "Esc", 1), (None, "", 1), *_symbols(*((f"F{n}", f"F{n}") for n in range(1, 5))),
     (None, "", 0.5), *_symbols(*((f"F{n}", f"F{n}") for n in range(5, 9))),
     (None, "", 0.5), *_symbols(*((f"F{n}", f"F{n}") for n in range(9, 13)))],
    [*_symbols(("GRAVE", "`"), *((n, n) for n in "1234567890"), ("MINUS", "-"), ("EQUAL", "=")),
     ("BACKSPACE", "Back", 2)],
    [("TAB", "Tab", 1.5), *_letters("QWERTYUIOP"), *_symbols(("LBRACE", "["), ("RBRACE", "]")),
     ("BACKSLASH", "\\", 1.5)],
    [("CAPS", "Caps", 1.75), *_letters("ASDFGHJKL"), *_symbols(("SEMICOLON", ";"), ("APOSTROPHE", "'")),
     ("ENTER", "Enter", 2.25)],
    [("SHIFT", "Shift", 2.25), *_letters("ZXCVBNM"), *_symbols(("COMMA", ","), ("DOT", "."), ("SLASH", "/")),
     ("SHIFT", "Shift", 2.75), (None, "", 1.5), ("UP", "\u2191", 1)],
    [("CTRL", "Ctrl", 1.25), ("SUPER", "Win", 1.25), ("ALT", "Alt", 1.25), ("SPACE", "", 7.5),
     ("ALT", "Alt", 1.25), ("SUPER", "Win", 1.25), ("CTRL", "Ctrl", 1.25),
     (None, "", 0.5), ("LEFT", "\u2190", 1), ("DOWN", "\u2193", 1), ("RIGHT", "\u2192", 1)],
]

# evdev names onto layout ids. Left and right modifiers are one key on screen.
EVDEV_TO_KEY: dict[str, str] = {
    **{f"KEY_{n}": n for n in "1234567890"},
    **{f"KEY_{c}": c for c in "QWERTYUIOPASDFGHJKLZXCVBNM"},
    **{f"KEY_F{n}": f"F{n}" for n in range(1, 13)},
    "KEY_ESC": "ESC",
    "KEY_GRAVE": "GRAVE",
    "KEY_MINUS": "MINUS",
    "KEY_EQUAL": "EQUAL",
    "KEY_BACKSPACE": "BACKSPACE",
    "KEY_TAB": "TAB",
    "KEY_LEFTBRACE": "LBRACE",
    "KEY_RIGHTBRACE": "RBRACE",
    "KEY_BACKSLASH": "BACKSLASH",
    "KEY_CAPSLOCK": "CAPS",
    "KEY_SEMICOLON": "SEMICOLON",
    "KEY_APOSTROPHE": "APOSTROPHE",
    "KEY_ENTER": "ENTER",
    "KEY_COMMA": "COMMA",
    "KEY_DOT": "DOT",
    "KEY_SLASH": "SLASH",
    "KEY_UP": "UP",
    "KEY_DOWN": "DOWN",
    "KEY_LEFT": "LEFT",
    "KEY_RIGHT": "RIGHT",
    "KEY_LEFTSHIFT": "SHIFT",
    "KEY_RIGHTSHIFT": "SHIFT",
    "KEY_LEFTCTRL": "CTRL",
    "KEY_RIGHTCTRL": "CTRL",
    "KEY_LEFTALT": "ALT",
    "KEY_RIGHTALT": "ALT",
    "KEY_LEFTMETA": "SUPER",
    "KEY_RIGHTMETA": "SUPER",
    "KEY_SPACE": "SPACE",
    # Mouse buttons, the left, middle (wheel click) and right ones. Movement
    # and the rest of a mouse's buttons are never looked at.
    "BTN_LEFT": "LMB",
    "BTN_MIDDLE": "MMB",
    "BTN_RIGHT": "RMB",
}

MOUSE_KEYS = ("LMB", "MMB", "RMB")

LAYOUT_KEYS = frozenset(EVDEV_TO_KEY.values())

# Keyboard layouts the panel can be labelled for. Key ids, and so the keys
# saved beside clips and the keys taken off the panel, name the physical key
# evdev reports (KEY_Q is the key right of Tab on every keyboard), so a layout
# only changes what is printed on a key, never which key lights up. LAYOUT
# above is the QWERTY one.
KEY_LAYOUTS = ("qwerty", "azerty")
DEFAULT_KEY_LAYOUT = "qwerty"

# Labels that differ from LAYOUT's, by key id. On AZERTY the physical Q, W and
# A keys print A, Z and Q. The number row keeps 1 to 5, the names games and
# players use for those keys.
_LAYOUT_LABELS: dict[str, dict[str, str]] = {
    "azerty": {"Q": "A", "W": "Z", "A": "Q", "Z": "W"},
}


def normalize_key_layout(name: object) -> str:
    """*name* when it is a known layout, the default otherwise."""
    value = str(name or "").strip().lower()
    return value if value in KEY_LAYOUTS else DEFAULT_KEY_LAYOUT


# How much of the keyboard the panel shows: the whole LAYOUT, or just the
# movement keys and the space bar, packed together.
KEY_VIEWS = ("compact", "full", "custom")
DEFAULT_KEY_VIEW = "compact"

COMPACT_LAYOUT: list[list[tuple[Optional[str], str, float]]] = [
    [("Q", "Q", 1), ("W", "W", 1), ("E", "E", 1)],
    [("A", "A", 1), ("S", "S", 1), ("D", "D", 1)],
    [("SPACE", "", 3)],
]


def _crop(rows: list) -> list:
    """Rows with the empty space around the keys taken off: trailing gaps,
    empty rows at the top and bottom, and the room all rows leave on the left."""
    rows = [[i for i in row] for row in rows]
    for row in rows:
        while row and row[-1][0] is None:
            row.pop()
    while rows and not rows[0]:
        rows.pop(0)
    while rows and not rows[-1]:
        rows.pop()

    def lead(row: list) -> float:
        total = 0.0
        for key, _, span in row:
            if key is not None:
                return total
            total += span
        return total

    left = min((lead(r) for r in rows if r), default=0.0)
    out = []
    for row in rows:
        row, cut = list(row), left
        while cut > 0 and row and row[0][0] is None:
            key, label, span = row[0]
            if span <= cut + 1e-9:
                cut -= span
                row.pop(0)
            else:
                row[0] = (key, label, span - cut)
                cut = 0
        out.append(row)
    return out


def normalize_key_view(name: object) -> str:
    """*name* when it is a known view, the default otherwise. A custom view
    travels as "custom:Q,W,SHIFT", the keys it shows after the colon."""
    value = str(name or "").strip()
    low = value.lower()
    if low in ("compact", "full"):
        return low
    if low.startswith("custom:"):
        ids = custom_key_ids(value[7:].split(","))
        if ids:
            return "custom:" + ",".join(ids)
    return DEFAULT_KEY_VIEW


def custom_key_ids(keys: object) -> list[str]:
    """The keys of *keys* that are on the keyboard, once each, in order. Mouse
    buttons are not part of a custom keyboard; they have their own switch."""
    seen: list[str] = []
    for key in keys or ():
        key = str(key).strip().upper()
        if key in LAYOUT_KEYS and key not in MOUSE_KEYS and key not in seen:
            seen.append(key)
    return seen


def effective_hidden(view: object, hidden: Iterable[str] = ()) -> frozenset[str]:
    """Every key that is not on the panel for *view*, with the keys the user
    took off it. These are never recorded, so a chat typed mid-game cannot be
    read from a clip. The mouse is always on the panel unless taken off."""
    on_panel = {key for row in layout_rows(DEFAULT_KEY_LAYOUT, view) for key, _, _ in row if key}
    on_panel |= set(MOUSE_KEYS)
    return frozenset(LAYOUT_KEYS - (on_panel - set(hidden)))


def view_spec(view: object, custom: object = ()) -> str:
    """The view to draw: "custom" plus its keys becomes "custom:...", with
    no keys picked it is the compact view."""
    if str(view or "").strip().lower() == "custom":
        ids = custom_key_ids(custom)
        return "custom:" + ",".join(ids) if ids else DEFAULT_KEY_VIEW
    return normalize_key_view(view)


def layout_rows(name: object = DEFAULT_KEY_LAYOUT,
                view: object = "full") -> list[list[tuple[Optional[str], str, float]]]:
    """LAYOUT (or the compact one, for view "compact") with the labels of
    layout *name*. Same keys, same widths."""
    labels = _LAYOUT_LABELS.get(normalize_key_layout(name), {})
    view = normalize_key_view(view)
    if view.startswith("custom:"):
        # The keyboard as it is, with only the picked keys drawn, cropped to them.
        wanted = set(view[7:].split(","))
        rows = _crop([[item if item[0] in wanted else (None, "", item[2]) for item in row]
                      for row in FULL_LAYOUT])
    else:
        rows = COMPACT_LAYOUT if view == "compact" else LAYOUT
    return [[(key, labels.get(key, label) if key is not None else label, span)
             for key, label, span in row] for row in rows]


class KeyRing:
    """Presses and releases of layout keys over the last *horizon* seconds,
    in memory only."""

    def __init__(self, horizon: float) -> None:
        self.horizon = horizon
        # Keys the user took off the panel: never recorded (#258).
        self.hidden: frozenset[str] = frozenset()
        self._events: deque[tuple[float, str, bool]] = deque()
        # Several physical keys can share one layout key (both shifts), so a
        # key is up only when every one of them is.
        self._held: dict[str, set[str]] = {}

    def record(self, evdev_name: str, down: bool, at: Optional[float] = None) -> Optional[tuple[str, bool]]:
        """Note one key event. Returns (layout key, now down) when what the
        layout shows changed, None otherwise."""
        key = EVDEV_TO_KEY.get(evdev_name)
        if key is None or key in self.hidden:
            return None
        now = time.monotonic() if at is None else at
        held = self._held.setdefault(key, set())
        was_down = bool(held)
        if down:
            held.add(evdev_name)
        else:
            held.discard(evdev_name)
        if bool(held) == was_down:
            return None
        self._events.append((now, key, bool(held)))
        self._trim(now)
        return key, bool(held)

    def hide(self, keys: Iterable[str]) -> None:
        """Stop recording *keys*, and forget what was already kept of them."""
        self.hidden = frozenset(keys)
        for key in self.hidden:
            self._held.pop(key, None)
        self._events = deque(e for e in self._events if e[1] not in self.hidden)

    def _trim(self, now: float) -> None:
        cutoff = now - self.horizon
        while self._events and self._events[0][0] < cutoff:
            self._events.popleft()

    def intervals(self, start: float, end: float) -> list[list]:
        """[[from, to, key], ...] for every press overlapping start..end,
        relative to start and clamped to the window."""
        open_at: dict[str, float] = {}
        out: list[list] = []
        for at, key, down in self._events:
            if at > end:
                break
            if down:
                open_at[key] = at
            elif key in open_at:
                begun = open_at.pop(key)
                if at >= start:
                    out.append([max(begun, start) - start, at - start, key])
        for key, begun in open_at.items():
            out.append([max(begun, start) - start, end - start, key])
        out.sort(key=lambda item: (item[0], item[2]))
        return [[round(a, 3), round(b, 3), k] for a, b, k in out if b > a]


def sidecar_path(slug: str) -> Path:
    return KEYS_DIR / f"{slug}.json"


def save_sidecar(slug: str, intervals: list[list]) -> None:
    """Write a clip's keys, readable by the user only."""
    KEYS_DIR.mkdir(parents=True, exist_ok=True)
    path = sidecar_path(slug)
    tmp = path.with_suffix(".json.tmp")
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as fh:
        json.dump({"version": 1, "keys": intervals}, fh)
    tmp.replace(path)


def load_sidecar(slug: str) -> Optional[list[list]]:
    try:
        data = json.loads(sidecar_path(slug).read_text())
    except FileNotFoundError:
        return None
    except (OSError, ValueError) as exc:
        log.warning("Cannot read the keys saved with %s: %s", slug, exc)
        return None
    keys = data.get("keys") if isinstance(data, dict) else None
    if not isinstance(keys, list):
        return None
    return [k for k in keys if isinstance(k, list) and len(k) == 3 and k[2] in LAYOUT_KEYS]


def move_sidecar(old_slug: str, new_slug: str) -> None:
    try:
        sidecar_path(old_slug).replace(sidecar_path(new_slug))
    except FileNotFoundError:
        pass
    except OSError as exc:
        log.warning("Could not move the keys saved with %s: %s", old_slug, exc)


def delete_sidecar(slug: str) -> None:
    try:
        sidecar_path(slug).unlink()
    except FileNotFoundError:
        pass
    except OSError as exc:
        log.warning("Could not delete the keys saved with %s: %s", slug, exc)


def cut_intervals(intervals: Iterable[list], start: float, end: float) -> list[list]:
    """The part of *intervals* inside start..end, re-based to start, for a
    trim."""
    out = []
    for a, b, key in intervals:
        lo, hi = max(a, start), min(b, end)
        if hi > lo:
            out.append([round(lo - start, 3), round(hi - start, 3), key])
    return out
