from datetime import datetime,timedelta,timezone
import pytest
from pyweb.http_client import ServiceHttp

def test_conditional_date_header():
    with ServiceHttp("https://example.com") as client:
        child=client.if_modified_since(datetime(2026,1,1,4,30,tzinfo=timezone(timedelta(hours=4,minutes=30))))
        assert dict(child._options.headers)["if-modified-since"]=="Thu, 01 Jan 2026 00:00:00 GMT"
        assert "if-modified-since" not in dict(client._options.headers)
        with pytest.raises(ValueError):client.if_modified_since(datetime(2026,1,1))
