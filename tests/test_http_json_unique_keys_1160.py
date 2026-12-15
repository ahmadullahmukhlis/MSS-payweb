from unittest.mock import Mock
import pytest
from pyweb.http_client import ServiceHttp
def test_strict_http_json_rejects_nested_duplicate_fields():
    service=ServiceHttp("https://example.com")
    try:
        service.get_bytes=Mock(return_value=b'{"data":{"a":1,"a":2}}')
        with pytest.raises(ValueError,match="Duplicate"):service.get_json("/test")
        service.get_bytes.return_value=b'{"data":{"a":1}}'
        assert service.get_json("/test")=={"data":{"a":1}}
    finally:service.close()
