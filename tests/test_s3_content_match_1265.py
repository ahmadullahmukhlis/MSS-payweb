import hashlib
from unittest.mock import Mock
import pytest
from pyweb.s3_storage import S3Storage

def test_s3_checksum_verification():
    storage=S3Storage("bucket",client=Mock())
    checksum=hashlib.sha256(b"abc").hexdigest()
    storage.checksum=Mock(return_value=checksum)
    with pytest.raises(ValueError):storage.matches_checksum("file","invalid")
    storage.checksum.assert_not_called()
    assert storage.matches_checksum("file",checksum.upper())
    assert not storage.matches_checksum("file","0"*64)
