from unittest.mock import Mock
import pytest
from pyweb.s3_storage import S3Storage

def test_presigned_upload_preserves_key_scope():
    client=Mock()
    disk=S3Storage("bucket",prefix="private",client=client)
    disk.temporary_upload_url("item",expires=60,content_type="image/png")
    client.generate_presigned_url.assert_called_once_with("put_object",Params={"Bucket":"bucket","Key":"private/item","ContentType":"image/png"},ExpiresIn=60,HttpMethod="PUT")
    with pytest.raises(ValueError):disk.temporary_upload_url("../item")
    with pytest.raises(ValueError):disk.temporary_upload_url("item",expires=True)
