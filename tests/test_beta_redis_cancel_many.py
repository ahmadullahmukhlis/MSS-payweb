import pytest
from pyweb.redis_job_queue import RedisQueue


def test_cancel_many_preflights_and_preserves_outcomes(monkeypatch):
    queue = RedisQueue(object())
    calls = []
    def cancel(identity):
        calls.append(identity)
        return identity == "a" * 32
    monkeypatch.setattr(queue, "cancel", cancel)
    with pytest.raises(ValueError):
        queue.cancel_many(["a" * 32, "invalid"])
    with pytest.raises(ValueError):
        queue.cancel_many(["a" * 32, "a" * 32])
    assert calls == []
    assert queue.cancel_many(["a" * 32, "b" * 32]) == {"a" * 32: True, "b" * 32: False}
    assert calls == ["a" * 32, "b" * 32]
