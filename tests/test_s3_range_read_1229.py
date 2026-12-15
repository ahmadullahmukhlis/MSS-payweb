from io import BytesIO
from unittest.mock import Mock
import pytest
from pyweb.s3_storage import S3Storage

def test_s3_range_read():
    client=Mock()
    body=BytesIO(b"cd")
    client.get_object.return_value={"Body":body,"ContentRange":"bytes 2-3/10"}
    storage=S3Storage("bucket",client=client)
    assert storage.read_range("file",2,2)==b"cd"
    client.get_object.assert_called_once_with(Bucket="bucket",Key="file",Range="bytes=2-3")
    assert body.closed
    bad=BytesIO(b"bad")
    client.get_object.return_value={"Body":bad}
    with pytest.raises(ValueError):storage.read_range("file",0,2)
    assert bad.closed
    with pytest.raises(ValueError):storage.read_range("file",-1,2)
