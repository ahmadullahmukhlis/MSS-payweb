import json
import pytest
from pyweb.redis_broadcast import RedisSubscription


def test_receive_node_budget():
    class Client:
        calls = 0
        def get_message(self, **kwargs):
            self.calls += 1
            return {"type": "message", "channel": "key", "data": json.dumps({"id": "a"*32, "payload": [1,2]})}
    client = Client()
    sub = RedisSubscription(client, "key")
    with pytest.raises(ValueError, match="node budget"):
        sub.receive(max_nodes=False)
    assert client.calls == 0
    assert sub.receive(max_nodes=4) is None
    assert sub.receive(max_nodes=5)["payload"] == [1,2]
    assert sub.receive_many(limit=2, timeout=0, max_nodes=4) == []
