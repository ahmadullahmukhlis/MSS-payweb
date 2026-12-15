import hashlib
from unittest.mock import Mock
import pytest
from pyweb.s3_storage import S3Storage

def test_verified_upload_does_not_transfer_mismatch():
    client=Mock()
    storage=S3Storage("bucket",client=client)
    with pytest.raises(ValueError):storage.put_verified("file",[b"a",b"b"],"0"*64,max_bytes=2)
    client.upload_fileobj.assert_not_called()
    assert storage.put_verified("file",[b"a",b"b"],hashlib.sha256(b"ab").hexdigest(),max_bytes=2)==2
    client.upload_fileobj.assert_called_once()
