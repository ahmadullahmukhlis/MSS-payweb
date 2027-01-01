import json
import pytest
from pyweb.redis_job_queue import RedisQueue


def test_named_status_deduplicates_lookup_and_preserves_names():
    calls = []
    class Client:
        def hmget(self, key, identities):
            calls.append(tuple(identities))
            return [json.dumps({"name": "job", "state": "pending", "attempts": 0, "maximum": 3}), None]
    queue = RedisQueue(Client())
    a, b = "a"*32, "b"*32
    with pytest.raises(ValueError):
        queue.status_named({"": a})
    assert not calls
    result = queue.status_named({"first": a, "second": a, "missing": b})
    assert calls == [(a,b)]
    assert result["first"] == result["second"]
    assert result["first"] is not result["second"]
    assert result["missing"] is None
