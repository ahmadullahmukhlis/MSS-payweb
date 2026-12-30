import pytest
from pyweb.services import Cache


def test_cache_does_not_store_deferred_loader_results():
    cache=Cache()
    def values():yield 1
    async def async_values():yield 1
    generator=values()
    for callback in (lambda:generator,async_values):
        with pytest.raises(TypeError,match="Expected completed cache loader"):
            cache.remember("key",callback)
        assert not cache.has("key")
    assert generator.gi_frame is None
    assert cache.remember("key",lambda:7)==7
    assert cache.remember("key",lambda:8)==7
