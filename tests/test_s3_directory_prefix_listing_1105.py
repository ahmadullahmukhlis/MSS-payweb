from unittest.mock import Mock
from pyweb.s3_storage import S3Storage

def test_directory_prefix_scope_and_pagination():
    client=Mock()
    client.list_objects_v2.return_value={"CommonPrefixes":[{"Prefix":"private/a/b/"},{"Prefix":"other/a/"},{"Prefix":"private/a/b/c/"}],"IsTruncated":True,"NextContinuationToken":"next"}
    disk=S3Storage("bucket",prefix="private",client=client)
    assert disk.directories_page("a",limit=2,cursor="old")=={"directories":["a/b"],"next_cursor":"next"}
    client.list_objects_v2.assert_called_once_with(Bucket="bucket",Prefix="private/a/",Delimiter="/",MaxKeys=2,ContinuationToken="old")
