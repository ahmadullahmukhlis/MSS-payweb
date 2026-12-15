from unittest.mock import Mock
from pyweb.s3_storage import S3Storage

def test_content_type_uses_head_only():
    client=Mock()
    client.head_object.return_value={"ContentType":"application/pdf"}
    disk=S3Storage("bucket",prefix="app",client=client)
    assert disk.content_type("document")=="application/pdf"
    client.head_object.assert_called_once_with(Bucket="bucket",Key="app/document")
    client.get_object.assert_not_called()
    client.head_object.return_value={}
    assert disk.content_type("document") is None
