import pytest
from pyweb.http_ndjson_stream import *
def test_bytes():
    assert ndjson_bytes([{"a":1}])==b'{"a":1}\n'
def test_decode():
    assert ndjson_from_bytes(b'{"a":1}\n')==({"a":1},)
def test_require():
    with pytest.raises(ValueError):ndjson_require_records([{}],lambda r:False)
def test_response():
    assert ndjson_validated_response([{}],lambda r:True).media_type=="application/x-ndjson"
def test_dependency():
    assert callable(ndjson_dependency())
