import pytest
from pyweb.redis_job_queue import RedisQueue


def test_handler_batch_preflight_and_replacement():
    queue = RedisQueue(object())
    def first(payload, job):
        return 1

    def second(payload, job):
        return 2

    async def invalid(payload, job):
        return 3

    queue.register("first", first)
    with pytest.raises(TypeError):
        queue.register_many({"second": second, "invalid": invalid})
    assert queue.registered_names() == ("first",)
    with pytest.raises(ValueError):
        queue.register_many({"first": second, "second": second})
    assert queue.handlers["first"] is first
    assert queue.register_many({"first": second, "second": second}, replace=True) == 2
    assert queue.handlers["first"] is second
    assert queue.registered_names() == ("first", "second")
