import pytest
from pyweb.queue_handler_failures import RetryableHandler,RetryPolicy

def test_registration():
    with pytest.raises(ValueError):RetryableHandler(None)
    with pytest.raises(ValueError):RetryableHandler(lambda x:x,retry_on=(KeyboardInterrupt,))
    with pytest.raises(ValueError):RetryableHandler(lambda x:x,policy=None)
    assert RetryableHandler(lambda x:x,RetryPolicy())(42,None)==42
