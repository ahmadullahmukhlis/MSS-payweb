import pytest
from pyweb.redis_broadcast import RedisBroadcast


def test_broadcast_node_budget_precedes_delivery():
    calls = []
    class Client:
        def publish(self, key, raw):
            calls.append(key)
            return 1
    bus = RedisBroadcast(client=Client())
    with pytest.raises(ValueError, match="node budget"):
        bus.publish("a", [1,2], max_nodes=4)
    with pytest.raises(ValueError, match="node budget"):
        bus.publish_many({"a": 1, "b": [1,2]}, max_nodes=4)
    assert calls == []
    assert bus.publish("a", 1, max_nodes=3)["subscribers"] == 1
