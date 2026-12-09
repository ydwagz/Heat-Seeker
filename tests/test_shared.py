"""The server-wide cache and request spacing that let many web visitors share one set of requests."""

import threading
import time

import pytest

import core.shared as shared


class FakeClock:
    def __init__(self):
        self.now = 100.0

    def __call__(self):
        return self.now


def test_timed_cache_fetches_once_while_fresh():
    clock, calls = FakeClock(), []
    cache = shared.TimedCache(600, clock=clock)

    def fetch():
        calls.append(1)
        return len(calls)

    assert cache.get("georgia", fetch) == 1
    clock.now += 599
    assert cache.get("georgia", fetch) == 1  # still fresh: no new request
    assert cache.get("world", fetch) == 2  # another key is its own request
    clock.now += 2
    assert cache.get("georgia", fetch) == 3  # expired: asked again
    assert len(calls) == 3


def test_timed_cache_does_not_keep_errors():
    cache = shared.TimedCache(600, clock=FakeClock())

    def broken():
        raise RuntimeError("FIRMS is down")

    with pytest.raises(RuntimeError):
        cache.get("georgia", broken)
    assert cache.get("georgia", lambda: "ok") == "ok"  # the next visitor tries again


def test_timed_cache_fetches_once_for_parallel_callers():
    cache, calls, results = shared.TimedCache(600), [], []

    def slow():
        calls.append(1)
        time.sleep(0.2)
        return "fires"

    threads = [threading.Thread(target=lambda: results.append(cache.get("georgia", slow))) for _ in range(8)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    assert calls == [1] and results == ["fires"] * 8


def test_gate_sleeps_only_the_rest_of_the_gap(monkeypatch):
    clock, sleeps = FakeClock(), []

    def fake_sleep(seconds):
        sleeps.append(round(seconds, 3))
        clock.now += seconds

    monkeypatch.setattr(shared.time, "sleep", fake_sleep)
    gate = shared.RequestGate(1.0, clock=clock)
    gate.wait()
    assert sleeps == []  # the first request goes at once
    clock.now += 0.3
    gate.wait()
    assert sleeps == [0.7]  # only what is left of the second
    clock.now += 5
    gate.wait()
    assert sleeps == [0.7]  # long enough ago: no pause
