from unittest.mock import Mock
import pytest
from pyweb.http_retry_policy import RetryPolicy

def test_retry_and_close():
    first, last = Mock(status_code=503), Mock(status_code=200)
    send = Mock(side_effect=[first, last])
    wait = Mock()
    assert RetryPolicy().execute("GET", send, wait=wait) is last
    first.close.assert_called_once()
    wait.assert_called_once_with(0.25)

def test_post_not_retried():
    send = Mock(return_value=Mock(status_code=503))
    RetryPolicy().execute("POST", send)
    send.assert_called_once()

def test_invalid():
    with pytest.raises(ValueError):
        RetryPolicy(attempts=0)
