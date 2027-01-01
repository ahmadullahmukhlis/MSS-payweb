import pytest
from pyweb.redis_job_queue import RedisQueue


def test_unregister_many_preflight_and_outcomes():
    queue = RedisQueue(object())
    handler = lambda payload, job: None
    queue.register_many({"a": handler, "b": handler})
    with pytest.raises(KeyError):
        queue.unregister_many(["a", "missing"], require_all=True)
    assert queue.registered_names() == ("a", "b")
    with pytest.raises(ValueError):
        queue.unregister_many(["a", "a"])
    assert queue.unregister_many(["a", "missing"]) == {"a": True, "missing": False}
    assert queue.registered_names() == ("b",)
