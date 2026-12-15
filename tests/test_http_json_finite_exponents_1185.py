from unittest.mock import Mock
import pytest
from pyweb.http_client import ServiceHttp

def test_json_exponent_overflow():
    with ServiceHttp("https://example.com") as service:
        service.get_bytes=Mock(return_value=b'{"amount":1e999}')
        with pytest.raises(ValueError,match="Nonfinite"):service.get_json("/data")
        service.get_bytes.return_value=b'{"amount":1e2}'
        assert service.get_json("/data")=={"amount":100.0}
