import pytest
from pyweb.redis_broadcast import RedisBroadcast


def test_subscription_handle_invalid_after_context_exit():
    class PubSub:
        closed = False
        def subscribe(self, key):
            self.key = key
        def get_message(self, **kwargs):
            assert not self.closed
            return {"type": "subscribe", "channel": self.key}
        def close(self):
            self.closed = True
    pubsub = PubSub()
    class Client:
        def pubsub(self, **kwargs):
            return pubsub
    with RedisBroadcast(client=Client()).subscribe("events") as subscription:
        assert subscription.receive(0) is None
    assert pubsub.closed
    with pytest.raises(RuntimeError, match="subscription closed"):
        subscription.receive(0)
    with pytest.raises(RuntimeError, match="subscription closed"):
        subscription.receive_many(timeout=0)
