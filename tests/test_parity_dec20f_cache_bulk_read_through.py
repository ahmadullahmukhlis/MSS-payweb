import pytest
from pyweb.cache_bulk_read_through import BulkCache

def test_bulk_loader_contract():
    from pyweb.services import Cache
    with pytest.raises(TypeError,match="Expected cache backend"):
        BulkCache({})
    cache=BulkCache(Cache())
    async def loader(keys):return {key:1 for key in keys}
    with pytest.raises(TypeError):cache.get_many(["a"],loader)
    with pytest.raises(TypeError):cache.refresh_many(["a"],loader)
    with pytest.raises(ValueError):cache.cached_entries(["x"*513])
    assert cache.cached_entries(["a"])=={}
