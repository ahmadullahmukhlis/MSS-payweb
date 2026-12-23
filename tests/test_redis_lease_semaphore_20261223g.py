from unittest.mock import Mock
import pytest
from pyweb.redis_lease_semaphore import RedisSemaphore,lease_duration
def test_acquire_release():
    redis=Mock();redis.eval.return_value=1;redis.zrem.return_value=1
    semaphore=RedisSemaphore(redis,"work",capacity=2)
    with semaphore.permit() as token:
        assert len(token)==64
        assert semaphore.renew(token)
    redis.zrem.assert_called_once_with(semaphore.key,token)
    assert semaphore.available()==1
def test_denial():
    redis=Mock();redis.eval.return_value=0
    with pytest.raises(TimeoutError):RedisSemaphore(redis,"work").require()
    with pytest.raises(ValueError):lease_duration(0)
