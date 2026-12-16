from unittest.mock import Mock
import pytest
from pyweb.http_client import ServiceHttp

def test_http_json_rejects_unpaired_surrogates():
    with ServiceHttp("https://example.com") as service:
        service.get_bytes=Mock(return_value=br'{"name":"\ud800"}')
        with pytest.raises(ValueError):service.get_json("/data")
        service.get_bytes.return_value=br'["\ud83d\ude00"]'
        assert service.get_json("/data")==["😀"]
