import pytest
from pyweb.redis_broadcast import RedisBroadcast


def test_injected_client_is_not_closed():
    class Client:
        def publish(self, key, raw):
            return 1
        def close(self):
            raise AssertionError("Caller owns client")
    client = Client()
    with RedisBroadcast(client=client) as bus:
        assert bus.publish("events", {})["subscribers"] == 1
    bus.close()
    with pytest.raises(RuntimeError, match="closed"):
        bus.publish("events", {})
    with pytest.raises(RuntimeError, match="closed"):
        with bus.subscribe("events"):
            pass


def test_invalid_subscriber_count():
    class Client:
        def publish(self, key, raw):
            return True
    with pytest.raises(RuntimeError, match="subscriber count"):
        RedisBroadcast(client=Client()).publish("events", {})
