import pytest
from pyweb.redis_broadcast import RedisBroadcast


class Client:
    def publish(self, *args):
        raise AssertionError("Invalid frame must not be published")


def test_ambiguous_object_keys_cannot_be_published():
    broadcast = RedisBroadcast(client=Client())
    with pytest.raises(ValueError):
        broadcast.publish("events", {1: "first", "1": "second"})


def test_overdeep_frame_cannot_be_published():
    payload = 1
    for _ in range(70):
        payload = [payload]
    with pytest.raises(ValueError):
        RedisBroadcast(client=Client()).publish("events", payload)
