from io import BytesIO
from unittest.mock import Mock
import pytest
from pyweb.s3_storage import S3Storage

def test_s3_chunks_close_response():
    client=Mock()
    body=BytesIO(b"abcde")
    client.get_object.return_value={"Body":body}
    disk=S3Storage("bucket",client=client,prefix="tenant")
    chunks=disk.iter_chunks("file",chunk_size=2)
    assert next(chunks)==b"ab"
    chunks.close()
    assert body.closed
    client.get_object.assert_called_once_with(Bucket="bucket",Key="tenant/file")
    with pytest.raises(ValueError):list(disk.iter_chunks("file",chunk_size=0))
