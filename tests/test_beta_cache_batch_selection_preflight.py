import pytest
from pyweb.services import Cache


def test_cache_batch_selection_validates_before_reading():
    cache=Cache()
    cache.put("name","Ada")
    cache.put(("tenant",1),None)
    for keys in (["name",[]],["name",{}],["name","name"],["name"]*501):
        with pytest.raises(ValueError,match="Invalid cache key selection"):
            cache.get_many(keys)
        assert cache.get("name")=="Ada"
    assert cache.get_many(["name",("tenant",1),"missing"],default=7)=={"name":"Ada",("tenant",1):None,"missing":7}
    assert cache.get_many([])=={}
