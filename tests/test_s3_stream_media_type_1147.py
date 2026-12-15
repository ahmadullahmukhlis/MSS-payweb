from unittest.mock import Mock
import pytest
from pyweb.s3_storage import S3Storage

def test_stream_media_type():
    client=Mock()
    disk=S3Storage("bucket",prefix="private",client=client)
    assert disk.put_stream("file",[b"a",b"b"],max_bytes=2,content_type="text/plain")==2
    assert client.upload_fileobj.call_args.args[1:]==("bucket","private/file")
    assert client.upload_fileobj.call_args.kwargs=={"ExtraArgs":{"ContentType":"text/plain"}}
    with pytest.raises(ValueError):disk.put_stream("file",[b"a"],max_bytes=1,content_type="bad\nheader")
    assert client.upload_fileobj.call_count==1
