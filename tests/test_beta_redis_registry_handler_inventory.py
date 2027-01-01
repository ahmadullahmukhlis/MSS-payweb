import pytest
from pyweb.redis_queue_registry import RedisQueueRegistry, RedisQueueSettings


def test_registry_handler_inventory_needs_no_redis_connection():
    settings = RedisQueueSettings("redis://localhost/0", names=("first", "second"))
    registry = RedisQueueRegistry(settings, {"first": {"job": lambda payload, job: None},
                                             "second": {}}, client=object())
    assert registry.handler_inventory() == {"first": ("job",), "second": ()}
    assert registry.handler_inventory(["second"]) == {"second": ()}
    with pytest.raises(ValueError):
        registry.handler_inventory(["first", "first"])
    with pytest.raises(KeyError):
        registry.handler_inventory(["missing"])
    registry.close()
    with pytest.raises(RuntimeError):
        registry.handler_inventory()
