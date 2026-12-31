import pytest
from types import SimpleNamespace
from pyweb.services import Cache
import pyweb.services as services


@pytest.mark.parametrize("method,expected", [
    ("has_many", {"a": True, "b": True, "missing": False}),
    ("ttl_many", {"a": 0.5, "b": 0.5, "missing": None}),
])
def test_batch_inspection_uses_one_clock_snapshot(monkeypatch, method, expected):
    clock = SimpleNamespace(monotonic=lambda: 100.0)
    monkeypatch.setattr(services, "time", clock)
    cache = Cache()
    cache.put_many({"a": None, "b": 2}, ttl=1)
    ticks = iter([100.5, 101.5, 102.0])
    clock.monotonic = lambda: next(ticks)
    assert getattr(cache, method)(["a", "b", "missing"]) == expected
