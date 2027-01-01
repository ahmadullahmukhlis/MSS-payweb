import pytest
from pyweb.redis_job_queue import RedisQueue


def test_named_dispatch_validates_names_and_preserves_correlation(monkeypatch):
    queue = RedisQueue(object())
    queue.register("job", lambda payload, job: None)
    calls = []
    monkeypatch.setattr(queue, "_run", lambda *args: calls.append(args) or 1)
    with pytest.raises(ValueError, match="record identifier"):
        queue.dispatch_named({"valid": ("job", {}, 0), "": ("job", {}, 0)})
    assert calls == []
    result = queue.dispatch_named({"a": ("job", {}, 0), "b": ("job", {}, 1)})
    assert list(result) == ["a", "b"]
    assert list(result.values()) == [call[1] for call in calls]
