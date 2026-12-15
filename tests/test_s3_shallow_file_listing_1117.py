from unittest.mock import Mock
from pyweb.s3_storage import S3Storage

def test_shallow_file_listing():
    client=Mock()
    client.list_objects_v2.return_value={"Contents":[{"Key":"private/a/file"},{"Key":"private/a/deep/file"}]}
    disk=S3Storage("bucket",prefix="private",client=client)
    assert disk.list_page("a",recursive=False)=={"files":["a/file"],"next_cursor":None}
    client.list_objects_v2.assert_called_once_with(Bucket="bucket",Prefix="private/a/",MaxKeys=100,Delimiter="/")
