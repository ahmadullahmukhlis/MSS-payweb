from types import SimpleNamespace
from pyweb.redis_queue_registry import RedisQueueRegistry, RedisQueueSettings


def test_detach_only_removes_owned_mapping():
    settings = RedisQueueSettings("redis://localhost:6379/0")
    first = RedisQueueRegistry(settings, {"default": {}}, client=object())
    second = RedisQueueRegistry(settings, {"default": {}}, client=object())
    target = SimpleNamespace()
    first.attach(target)
    assert second.detach(target) is False
    assert target.redis_queues is first.queues
    assert first.detach(target) is True
    assert first.detach(target) is False
    second.attach(target)
    assert target.redis_queues is second.queues
