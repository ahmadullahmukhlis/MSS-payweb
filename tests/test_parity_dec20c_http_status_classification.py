import pytest
from pyweb.http_status_classification import is_retryable_status

def test_retry_statuses():
    assert is_retryable_status(503)
    assert not is_retryable_status(401)
    assert not is_retryable_status(409)
    assert is_retryable_status(409,include_conflict=True)
    with pytest.raises(ValueError):is_retryable_status(999)
