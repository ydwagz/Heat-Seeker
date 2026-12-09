"""Sharing between visitors of the web version, which runs every visitor in one Python process.

Without this, each visitor would make its own NASA FIRMS and OpenStreetMap requests: a hundred
visitors would be a hundred times the requests, past FIRMS's limit and OpenStreetMap's rule of one
request a second. The desktop app and the phone app have one visitor, so for them nothing changes.
"""

from __future__ import annotations

import threading
import time
from typing import Callable, TypeVar

T = TypeVar("T")


class TimedCache:
    """Answers kept for `ttl_s` seconds. Visitors asking for the same key at the same moment wait
    for one request instead of each sending their own. A failed request isn't kept."""

    def __init__(self, ttl_s: float, clock: Callable[[], float] = time.monotonic):
        self.ttl_s = ttl_s
        self.clock = clock
        self.answers: dict = {}  # key -> (time fetched, value)
        self.locks: dict = {}
        self.guard = threading.Lock()

    def get(self, key, fetch: Callable[[], T]) -> T:
        with self.guard:
            lock = self.locks.setdefault(key, threading.Lock())
        with lock:
            kept = self.answers.get(key)
            if kept and self.clock() - kept[0] < self.ttl_s:
                return kept[1]
            value = fetch()
            self.answers[key] = (self.clock(), value)
            return value


class RequestGate:
    """At least `gap_s` seconds between two requests, whichever visitor sends them."""

    def __init__(self, gap_s: float, clock: Callable[[], float] = time.monotonic):
        self.gap_s = gap_s
        self.clock = clock
        self.last: float | None = None
        self.lock = threading.Lock()

    def wait(self):
        with self.lock:
            if self.last is not None:
                pause = self.last + self.gap_s - self.clock()
                if pause > 0:
                    time.sleep(pause)
            self.last = self.clock()
