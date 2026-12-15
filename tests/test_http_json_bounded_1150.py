from unittest.mock import Mock
import pytest
from pyweb.http_client import ServiceHttp

def test_json_decode_uses_bounded_download():
    service=ServiceHttp("https://example.test",client=Mock())
    service.get_bytes=Mock(return_value=b'{"ok":true}')
    assert service.get_json("/data",max_bytes=100)=={"ok":True}
    service.get_bytes.assert_called_once_with("/data",params=None,max_bytes=100)
    service.get_bytes.return_value=b'{"number":NaN}'
    with pytest.raises(ValueError):service.get_json("/data")
