from unittest.mock import Mock
from pyweb.s3_storage import S3Storage

def test_s3_size_uses_head_only():
    client=Mock()
    client.head_object.return_value={"ContentLength":42}
    storage=S3Storage("bucket",prefix="tenant",client=client)
    assert storage.size("file")==42
    client.head_object.assert_called_once_with(Bucket="bucket",Key="tenant/file")
    client.get_object.assert_not_called()
