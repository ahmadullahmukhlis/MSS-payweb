import json
import pytest
from pyweb.redis_job_queue import RedisQueue


def test_batch_status_aggregate_budget():
    raw = json.dumps({"name": "job", "state": "pending", "attempts": 0, "maximum": 3})
    class Client:
        def hmget(self, key, identities):
            return [raw, raw]
    queue = RedisQueue(Client())
    ids = ["a" * 32, "b" * 32]
    with pytest.raises(ValueError, match="Redis status byte budget exceeded"):
        queue.status_many(ids, max_bytes=len(raw))
    assert len(queue.status_many(ids, max_bytes=2 * len(raw))) == 2
