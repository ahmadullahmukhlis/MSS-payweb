import pytest
from pyweb.distributed import BroadcastBus


class NoDatabase:
    def transaction(self):
        raise AssertionError("Invalid messages must not access the database")


def test_multichannel_duplicate_json_keys_rejected():
    bus = BroadcastBus(NoDatabase())
    with pytest.raises(ValueError):
        bus.publish_channels({"valid": {"ok": True}, "invalid": {1: 1, "1": 2}})


def test_multichannel_total_bytes_rejected():
    bus = BroadcastBus(NoDatabase())
    with pytest.raises(ValueError, match="Payload budget exceeded"):
        bus.publish_channels({f"channel{i}": "x" * 60000 for i in range(20)})
