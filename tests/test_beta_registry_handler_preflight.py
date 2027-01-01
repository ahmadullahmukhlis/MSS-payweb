import pytest
from pyweb.redis_queue_registry import RedisQueueRegistry, RedisQueueSettings


def test_invalid_handler_rejected_before_client_creation(monkeypatch):
    import redis
    def unexpected(*args, **kwargs):
        raise AssertionError("Client must not be constructed")
    monkeypatch.setattr(redis.Redis, "from_url", unexpected)
    async def invalid(payload, job):
        return None
    with pytest.raises(TypeError):
        RedisQueueRegistry(RedisQueueSettings("redis://localhost/0"), {"default": {"invalid": invalid}})
