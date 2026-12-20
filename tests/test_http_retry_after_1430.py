import pytest
from datetime import datetime, timezone
from pyweb.http_retry_after import retry_after
def test_retry():
    assert retry_after("15")==15
    assert retry_after("999",maximum=10)==10
    now=datetime(2020,1,1,tzinfo=timezone.utc)
    assert retry_after("Wed, 01 Jan 2020 00:00:05 GMT",now)==5
    assert retry_after("Tue, 31 Dec 2019 00:00:00 GMT",now)==0
    with pytest.raises(ValueError): retry_after("-1")
