from datetime import datetime,timezone
import pytest
from pyweb.http_deprecation_metadata import deprecation_headers

def test_headers():
    start=datetime(2026,1,1,tzinfo=timezone.utc)
    end=datetime(2027,1,1,tzinfo=timezone.utc)
    assert deprecation_headers(deprecated_at=start,sunset_at=end)["Sunset"]=="Fri, 01 Jan 2027 00:00:00 GMT"
    with pytest.raises(ValueError):deprecation_headers(deprecated_at=end,sunset_at=start)
