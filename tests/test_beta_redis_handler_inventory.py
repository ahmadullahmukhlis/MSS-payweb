import pytest
from pyweb.redis_job_queue import RedisQueue


def test_handler_inventory_and_removal():
    queue = RedisQueue(object())
    queue.register("first", lambda payload, job: None)
    queue.register("second", lambda payload, job: None)
    assert queue.registered_names() == ("first", "second")
    assert queue.has_handler("first")
    assert queue.unregister("first") is True
    assert queue.unregister("first") is False
    assert queue.registered_names() == ("second",)
    assert not queue.has_handler("first")
    with pytest.raises(ValueError, match="Unknown job"):
        queue.dispatch("first")
