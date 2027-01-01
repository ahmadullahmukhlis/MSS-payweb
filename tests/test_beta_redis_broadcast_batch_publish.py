import json
import pytest
from pyweb.redis_broadcast import RedisBroadcast


class Client:
    def __init__(self):
        self.calls = []

    def publish(self, key, raw):
        self.calls.append((key, json.loads(raw)))
        return 2


def test_broadcast_batch_preflights_before_any_publication():
    client = Client()
    bus = RedisBroadcast(client=client)
    with pytest.raises(ValueError):
        bus.publish_many({"a": 1, "b": {1: 1, "1": 2}})
    with pytest.raises(ValueError):
        bus.publish_many({"a": 1, "b": 2}, max_bytes=1)
    assert client.calls == []
    result = bus.publish_many({"a": 1, "b": 2})
    assert list(result) == ["a", "b"]
    assert [event["payload"] for _, event in client.calls] == [1, 2]
    assert result["a"]["id"] == client.calls[0][1]["id"]
    assert result["b"]["subscribers"] == 2
