from datetime import datetime,timezone,timedelta
import pytest
from pyweb.http_retry_after import retry_after,retry_after_header

def test_retry_header():
    now=datetime(2026,1,1,tzinfo=timezone.utc)
    assert retry_after_header(30)=="30"
    assert retry_after(retry_after_header(now+timedelta(seconds=60)),now)==60
    with pytest.raises(ValueError):retry_after_header(-1)
