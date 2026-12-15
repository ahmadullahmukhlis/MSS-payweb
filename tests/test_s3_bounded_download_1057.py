import io
from unittest.mock import Mock
import pytest
from pyweb.s3_storage import S3Storage

def test_bounded_download_closes_stream():
    client=Mock();disk=S3Storage("bucket",prefix="private",client=client)
    body=io.BytesIO(b"abc")
    client.get_object.return_value={"Body":body}
    assert disk.get_bounded("item",max_bytes=3)==b"abc"
    assert body.closed
    client.get_object.assert_called_once_with(Bucket="bucket",Key="private/item")
    body=io.BytesIO(b"abcd")
    client.get_object.return_value={"Body":body}
    with pytest.raises(ValueError):disk.get_bounded("item",max_bytes=3)
    assert body.closed
