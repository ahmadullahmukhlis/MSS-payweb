from io import BytesIO
from unittest.mock import Mock
import pytest
from pyweb.s3_storage import S3Storage

def test_s3_json_read():
    client=Mock()
    storage=S3Storage("bucket",client=client)
    body=BytesIO(b'{"a":1}')
    client.get_object.return_value={"Body":body}
    assert storage.get_json("data")=={"a":1}
    assert body.closed
    for raw in (b'{"a":1,"a":2}',b'[NaN]',b'[1e999]'):
        body=BytesIO(raw)
        client.get_object.return_value={"Body":body}
        with pytest.raises(ValueError):storage.get_json("data")
        assert body.closed
