from types import SimpleNamespace
import pytest
from pyweb.redis_queue_registry import RedisQueueRegistry, RedisQueueSettings


def test_registry_attachment_cleanup():
    registry = RedisQueueRegistry(RedisQueueSettings("redis://localhost/0"), {"default": {}}, client=object())
    target = SimpleNamespace()
    with pytest.raises(RuntimeError, match="body failed"):
        with registry.attached(target):
            assert target.redis_queues is registry.queues
            raise RuntimeError("body failed")
    assert not hasattr(target, "redis_queues")
    assert registry.get() is registry.queues["default"]
    replacement = {}
    with registry.attached(target):
        target.redis_queues = replacement
    assert target.redis_queues is replacement
