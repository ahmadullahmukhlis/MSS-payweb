import pytest
from pyweb.http_ndjson_stream import ndjson_decode,ndjson_collect

@pytest.mark.parametrize("raw",[b'{"value":1e999}',b'{"value":"\\ud800"}',b'{"a":1,"a":2}',b'{"a":NaN}'])
def test_strict_record(raw):
    with pytest.raises(ValueError):ndjson_decode(raw)
    with pytest.raises(ValueError):ndjson_collect([raw+b'\n'])

def test_finite():
    assert ndjson_decode(b'{"value":1.5}')=={"value":1.5}
