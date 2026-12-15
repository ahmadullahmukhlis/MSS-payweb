import hashlib,io
from unittest.mock import Mock
from pyweb.s3_storage import S3Storage

def test_checksum_closes_private_object_body():
    client=Mock();body=io.BytesIO(b"object")
    client.get_object.return_value={"Body":body}
    disk=S3Storage("bucket",prefix="private",client=client)
    assert disk.checksum("file")==hashlib.sha256(b"object").hexdigest()
    assert body.closed
    client.get_object.assert_called_once_with(Bucket="bucket",Key="private/file")
