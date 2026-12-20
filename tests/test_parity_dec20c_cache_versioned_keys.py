from pyweb.cache_versioned_keys import VersionedCache
import pytest
from itertools import repeat

def test_versioned_batch():
    cache={}
    view=VersionedCache(cache,"orders","v1")
    cache[view.key("a")]=1
    assert view.get_many(["a","b","a"])=={"a":1,"b":None}
    assert view.with_version("v2").get_many(["a"])=={"a":None}
    with pytest.raises(ValueError):view.get_many(repeat("a"))
