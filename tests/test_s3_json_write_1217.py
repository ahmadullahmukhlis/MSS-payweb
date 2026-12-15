from unittest.mock import Mock
import pytest
from pyweb.s3_storage import S3Storage

def test_json_upload_validates_before_transfer():
    client=Mock()
    storage=S3Storage("bucket",client=client)
    assert storage.put_json("data",{"a":1})==7
    assert client.upload_fileobj.call_args.kwargs["ExtraArgs"]=={"ContentType":"application/json"}
    client.reset_mock()
    with pytest.raises(ValueError):storage.put_json("data",{"a":float("nan")})
    with pytest.raises(ValueError):storage.put_json("data",{"a":1},max_bytes=6)
    client.upload_fileobj.assert_not_called()
