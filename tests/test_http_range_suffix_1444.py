import pytest
from pyweb.http_range_suffix import resolve_byte_range as resolve
def test_ranges():
    assert resolve("bytes=0-9",100)==(0,9)
    assert resolve("bytes=90-",100)==(90,99)
    assert resolve("bytes=-5",100)==(95,99)
    assert resolve("bytes=100-",100) is None
    with pytest.raises(ValueError): resolve("bytes=0-1,4-5",100)
