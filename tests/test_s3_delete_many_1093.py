from unittest.mock import Mock
import pytest
from pyweb.s3_storage import S3Storage

def test_s3_batch_delete_scope_and_partial_errors():
    client=Mock()
    client.delete_objects.return_value={"Deleted":[{"Key":"private/a"}],"Errors":[{"Key":"private/b","Code":"AccessDenied"}]}
    disk=S3Storage("bucket",prefix="private",client=client)
    assert disk.delete_many(["a","b"])=={"deleted":["a"],"errors":[{"name":"b","code":"AccessDenied"}]}
    client.delete_objects.assert_called_once_with(Bucket="bucket",Delete={"Objects":[{"Key":"private/a"},{"Key":"private/b"}],"Quiet":False})
    with pytest.raises(ValueError):disk.delete_many(["a","../b"])
    assert client.delete_objects.call_count==1
