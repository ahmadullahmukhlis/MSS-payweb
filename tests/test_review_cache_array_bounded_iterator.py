import pytest
from itertools import repeat
from pyweb.cache_json_codec import cache_array_append
def test_bounded_append():
    assert cache_array_append(b"[1]",iter([2]))==b"[1,2]"
    with pytest.raises(ValueError):cache_array_append(b"[]",repeat(1))
