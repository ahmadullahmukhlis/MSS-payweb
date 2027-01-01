import pytest
from pyweb.redis_job_queue import RedisQueue


def test_retry_many_preflights_all_delays_and_requires_confirmation(monkeypatch):
    queue = RedisQueue(object())
    calls = []
    def retry(identity, *, confirmed, delay):
        calls.append((identity, confirmed, delay))
        return identity == "a" * 32
    monkeypatch.setattr(queue, "retry", retry)
    with pytest.raises(PermissionError):
        queue.retry_many({"a" * 32: 0})
    with pytest.raises(ValueError):
        queue.retry_many({"a" * 32: 0, "b" * 32: -1}, confirmed=True)
    assert calls == []
    assert queue.retry_many({"a" * 32: 0, "b" * 32: 5}, confirmed=True) == {
        "a" * 32: True, "b" * 32: False,
    }
    assert calls == [("a" * 32, True, 0), ("b" * 32, True, 5)]
