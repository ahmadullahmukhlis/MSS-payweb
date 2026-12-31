import pytest
from pyweb.distributed import BroadcastBus


class NoDatabase:
    def transaction(self):
        raise AssertionError("Invalid messages must not open a transaction")


def test_duplicate_json_keys_rejected_before_database_access():
    bus = BroadcastBus(NoDatabase())
    with pytest.raises(ValueError):
        bus.publish("events", {1: "first", "1": "second"})
    with pytest.raises(ValueError):
        bus.publish_many("events", [{"valid": True}, {1: "first", "1": "second"}])


def test_batch_budget_preflight():
    bus = BroadcastBus(NoDatabase())
    with pytest.raises(ValueError, match="Broadcast batch exceeds budget"):
        bus.publish_many("events", ["x" * 60000] * 20)
