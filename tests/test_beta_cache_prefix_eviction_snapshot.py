from types import SimpleNamespace
from pyweb.services import Cache
import pyweb.services as services


def test_prefix_eviction_uses_one_clock_snapshot(monkeypatch):
    clock = SimpleNamespace(monotonic=lambda: 100.0)
    monkeypatch.setattr(services, "time", clock)
    cache = Cache()
    cache.put_many({"prefix:a": 1, "prefix:b": 2, "other": 3}, ttl=1)
    ticks = iter([100.5, 101.5])
    clock.monotonic = lambda: next(ticks)
    assert cache.forget_prefix("prefix:") == 2
    clock.monotonic = lambda: 100.5
    assert cache.get("other") == 3
