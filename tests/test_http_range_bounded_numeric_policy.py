import pytest
from pyweb.http_range_suffix import resolve_byte_range

def test_range_limits():
    assert resolve_byte_range("bytes=-3",10)==(7,9)
    assert resolve_byte_range("bytes=2-999",10)==(2,9)
    assert resolve_byte_range("bytes=10-",10) is None
    with pytest.raises(ValueError):resolve_byte_range("bytes=0-",2**63)
    with pytest.raises(ValueError):resolve_byte_range("bytes=-"+str(2**63),10)
    with pytest.raises(ValueError):resolve_byte_range("bytes="+str(2**63)+"-",0)
