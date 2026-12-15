from unittest.mock import Mock
import pytest
from pyweb.s3_storage import S3Storage

def test_s3_text_decoding():
    storage=S3Storage("bucket",client=Mock())
    storage.get_bounded=Mock(return_value="سلام".encode("utf-8"))
    assert storage.get_text("message",max_bytes=8)=="سلام"
    storage.get_bounded.assert_called_once_with("message",max_bytes=8)
    storage.get_bounded.return_value=bytes([255])
    with pytest.raises(UnicodeDecodeError):storage.get_text("message")
