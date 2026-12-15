import pytest
from pyweb.http_client import ServiceHttp

def test_oversized_duration_rejected():
    with ServiceHttp("https://example.com") as client:
        for value in (10**1000,-10**1000,float("nan"),True):
            with pytest.raises(ValueError):client.timeout(value)
            with pytest.raises(ValueError):client.retry(delay=value)
        assert client.timeout(5)._options.timeout==5
