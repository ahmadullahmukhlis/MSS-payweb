from pyweb.services import Cache
import pyweb.services as services


def test_batch_pull_uses_one_expiry_snapshot(monkeypatch):
    cache = Cache()
    monkeypatch.setattr(services.time, "monotonic", lambda: 100.0)
    cache.put_many({"a": 1, "b": 2}, ttl=1)
    ticks = iter((100.5, 101.5, 102.0, 103.0))
    monkeypatch.setattr(services.time, "monotonic", lambda: next(ticks))
    assert cache.pull_many(["a", "b", "missing"], default="absent") == {
        "a": 1, "b": 2, "missing": "absent",
    }
