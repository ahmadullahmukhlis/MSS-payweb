from unittest.mock import Mock
import pytest
from pyweb.redis_stream_consumer import RedisStream
def test_consume():
    redis=Mock();redis.xreadgroup.return_value=[(b"events",[(b"1-0",{b"event":b'{"id":1}'})])];redis.xack.return_value=1
    stream=RedisStream(redis,"events","group","worker")
    assert stream.consume(lambda event:event.payload["id"]==1)==(("1-0",True),)
    redis.xack.assert_called_once_with("events","group","1-0")
def test_failure():
    redis=Mock();redis.xreadgroup.return_value=[(b"events",[(b"1-0",{b"event":b'{}'})])]
    with pytest.raises(RuntimeError):RedisStream(redis,"events","g","w").consume(lambda _:False)
    redis.xack.assert_not_called()
