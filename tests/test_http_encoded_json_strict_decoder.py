import gzip
import pytest
from pyweb.http_content_encoding_policy import stream_decode_json_strict

def test_strict_gzip_json():
    raw=gzip.compress(b'{"id":1}')
    assert stream_decode_json_strict([raw[:5],raw[5:]],"gzip")=={"id":1}
    for body in (b'{"id":1,"id":2}',b'{"value":1e999}',b'{"a":NaN}'):
        with pytest.raises(ValueError):stream_decode_json_strict([gzip.compress(body)],"gzip")
    with pytest.raises(ValueError):stream_decode_json_strict([b'[[[1]]]'],"identity",max_depth=2)
    with pytest.raises(ValueError):stream_decode_json_strict([raw],"gzip",maximum=2)
