import json
import pytest
from pyweb.redis_broadcast import RedisSubscription


def test_receive_many_nonblocking_drain_and_stop():
    class Client:
        def __init__(self):
            self.calls = 0
        def get_message(self, **kwargs):
            self.calls += 1
            assert kwargs["timeout"] == 0
            if self.calls == 3:
                return None
            return {"type": "message", "channel": "key",
                    "data": json.dumps({"id": "a"*32, "payload": self.calls})}
    client = Client()
    subscription = RedisSubscription(client, "key")
    with pytest.raises(ValueError):
        subscription.receive_many(limit=True)
    assert client.calls == 0
    assert [event["payload"] for event in subscription.receive_many(timeout=0)] == [1, 2]
    assert client.calls == 3
