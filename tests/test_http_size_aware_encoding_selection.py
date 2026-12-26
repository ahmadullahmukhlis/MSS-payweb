import pytest
from pyweb.http_accept_encoding_quality import encoding_smallest_representation

def test_quality_then_size():
    rows={"identity":b"abcdef","gzip":b"xy","br":b"x"}
    assert encoding_smallest_representation("gzip, br",rows)["encoding"]=="br"
    result=encoding_smallest_representation("gzip;q=1,br;q=0.5,identity;q=0",rows,vary="Origin")
    assert result["encoding"]=="gzip"
    assert result["headers"]=={"Vary":"Origin, Accept-Encoding","Content-Length":"2","Content-Encoding":"gzip"}
    assert encoding_smallest_representation("",rows)["encoding"]=="identity"
    assert encoding_smallest_representation("gzip;q=1,identity;q=0,br;q=0",rows,maximum_bytes=1) is None

def test_invalid_inventory():
    with pytest.raises(ValueError):
        encoding_smallest_representation(None,{"gzip":b"x","GZIP":b"x"})
