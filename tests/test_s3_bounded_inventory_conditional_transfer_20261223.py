
import io
import pytest
from unittest.mock import MagicMock
from pyweb.s3_storage import S3Storage

def test_inventory_and_transfer():
    client=MagicMock()
    storage=S3Storage("bucket",prefix="private",client=client)
    client.head_object.return_value={"ContentLength":3,"ContentType":"text/plain","ETag":'"abc"'}
    assert storage.etag("a")=='"abc"'
    assert storage.matches_size("a",3)
    assert storage.matches_content_type("a","text/plain")
    client.list_objects_v2.return_value={"Contents":[{"Key":"private/dir/a"}],"IsTruncated":False}
    assert storage.list_bounded("dir")==("dir/a",)
    assert storage.directory_size("dir")==3
    assert storage.object_manifest(["a"])["a"]["size"]==3
    body=io.BytesIO(b"abc")
    client.get_object.return_value={"Body":body}
    assert storage.open_if_match("a",'"abc"') is body
    client.get_object.assert_called_with(Bucket="bucket",Key="private/a",IfMatch='"abc"')
    assert storage.get_if_match("a",'"abc"',max_bytes=3)==b"abc"
    assert body.closed
    storage.copy_if_match("a","b",'"abc"')
    client.copy_object.assert_called_once_with(Bucket="bucket",Key="private/b",CopySource={"Bucket":"bucket","Key":"private/a"},CopySourceIfMatch='"abc"')
    storage.temporary_head_url("a",expires=10)
    client.generate_presigned_url.assert_called_once_with("head_object",Params={"Bucket":"bucket","Key":"private/a"},ExpiresIn=10,HttpMethod="HEAD")
    with pytest.raises(ValueError):
        storage.copy_if_match("a","a",'"abc"')

def test_repeated_cursor():
    client=MagicMock()
    client.list_objects_v2.return_value={"Contents":[],"IsTruncated":True,"NextContinuationToken":"same"}
    with pytest.raises(ValueError):
        S3Storage("bucket",client=client).list_bounded()
