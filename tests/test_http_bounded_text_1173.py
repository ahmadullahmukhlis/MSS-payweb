from unittest.mock import Mock
import pytest
from pyweb.http_client import ServiceHttp

def test_bounded_utf8_response():
    service=ServiceHttp("https://example.com")
    try:
        service.get_bytes=Mock(return_value="سلام".encode("utf-8"))
        assert service.get_text("/message",params={"id":1},max_bytes=20)=="سلام"
        service.get_bytes.assert_called_once_with("/message",params={"id":1},max_bytes=20)
        service.get_bytes.return_value=bytes([255])
        with pytest.raises(UnicodeDecodeError):service.get_text("/message")
    finally:service.close()
