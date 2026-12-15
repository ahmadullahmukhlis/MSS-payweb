from unittest.mock import Mock
import pytest
from pyweb.s3_storage import S3Storage
def test_upload_content_type():
    client=Mock()
    disk=S3Storage("bucket",prefix="private",client=client)
    disk.put("a",b"x",content_type="text/plain")
    client.put_object.assert_called_once_with(Bucket="bucket",Key="private/a",Body=b"x",ContentType="text/plain")
    with pytest.raises(ValueError):disk.put("b",b"x",content_type="bad\nheader")
    assert client.put_object.call_count==1
