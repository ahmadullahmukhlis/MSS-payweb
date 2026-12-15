from unittest.mock import Mock
import pytest
from pyweb.s3_storage import S3Storage

def test_upload_media_types():
    client=Mock()
    storage=S3Storage("bucket",client=client)
    storage.put("file",b"a",content_type="application/json")
    client.put_object.assert_called_once_with(Bucket="bucket",Key="file",Body=b"a",ContentType="application/json")
    assert storage.put_stream("file",[b"a"],max_bytes=1,content_type="text/plain")==1
    assert client.upload_fileobj.call_args.kwargs["ExtraArgs"]=={"ContentType":"text/plain"}
    with pytest.raises(ValueError):storage.put("file",b"a",content_type="text/plain\n")
