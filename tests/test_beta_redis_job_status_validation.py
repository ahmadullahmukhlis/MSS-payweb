import json
import pytest

from pyweb.redis_job_queue import RedisQueue


class Client:
    def __init__(self, record):
        self.record = record

    def hget(self, key, identity):
        return self.record


def test_redis_status_preserves_completed_state():
    record = {"name": "sample", "state": "completed", "attempts": 1, "maximum": 3, "payload": "private"}
    queue = RedisQueue(Client(json.dumps(record)))
    assert queue.status("a" * 32) == {key: record[key] for key in ("name", "state", "attempts", "maximum")}


@pytest.mark.parametrize("raw", [
    '{"name":"job","name":"other","state":"pending","attempts":0,"maximum":3}',
    '{"name":"job","state":"pending","attempts":true,"maximum":3}',
    '{"name":"job","state":"unknown","attempts":0,"maximum":3}',
])
def test_redis_status_rejects_invalid_records(raw):
    with pytest.raises(RuntimeError, match="Invalid stored job status"):
        RedisQueue(Client(raw)).status("a" * 32)
