import json
import pytest
from pyweb.redis_job_queue import RedisQueue


class Client:
    def hmget(self, key, identities):
        assert identities == ("a" * 32, "b" * 32)
        return [json.dumps({"name": "job", "state": "running", "attempts": 1,
                            "maximum": 3, "payload": "private", "token": "private"}), None]


def test_batch_status_redacts_and_preserves_missing_records():
    queue = RedisQueue(Client())
    assert queue.status_many(["a" * 32, "b" * 32]) == {
        "a" * 32: {"name": "job", "state": "running", "attempts": 1, "maximum": 3},
        "b" * 32: None,
    }
    assert queue.status_many([]) == {}
    with pytest.raises(ValueError):
        queue.status_many(["a" * 32, "a" * 32])
    with pytest.raises(ValueError):
        queue.status_many(["invalid"])
