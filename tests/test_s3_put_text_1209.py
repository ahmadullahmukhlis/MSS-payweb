from unittest.mock import Mock
import pytest
from pyweb.s3_storage import S3Storage

def test_s3_text_upload_byte_limit():
    client=Mock()
    storage=S3Storage("bucket",client=client)
    assert storage.put_text("message","سلام",max_bytes=8)==8
    assert client.upload_fileobj.call_args.kwargs["ExtraArgs"]=={"ContentType":"text/plain"}
    client.reset_mock()
    with pytest.raises(ValueError):storage.put_text("message","سلام",max_bytes=7)
    client.upload_fileobj.assert_not_called()
