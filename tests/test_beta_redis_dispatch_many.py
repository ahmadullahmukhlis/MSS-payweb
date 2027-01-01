import pytest
from pyweb.redis_job_queue import RedisQueue


def test_dispatch_many_preflights_complete_batch(monkeypatch):
    queue = RedisQueue(object())
    queue.register("job", lambda payload, job: None)
    calls = []
    monkeypatch.setattr(queue, "_run", lambda *args: calls.append(args) or 1)
    with pytest.raises(ValueError, match="Unknown job"):
        queue.dispatch_many([("job", {}, 0), ("missing", {}, 0)])
    with pytest.raises(ValueError, match="batch byte budget"):
        queue.dispatch_many([("job", {}, 0)], max_bytes=1)
    assert calls == []
    ids = queue.dispatch_many([("job", {"x": 1}, 0), ("job", {}, 5)])
    assert len(set(ids)) == 2
    assert [call[1] for call in calls] == list(ids)
    assert calls[1][4] == 5000
