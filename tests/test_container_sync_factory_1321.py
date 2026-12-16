import pytest
from pyweb.container import Container

def test_async_factory_does_not_cache_coroutine():
    container=Container()
    async def factory(c):return 1
    container.bind("service",factory,singleton=True)
    with pytest.raises(TypeError):container.resolve("service")
    assert not container.resolved("service")
    container.bind("service",lambda c:2,singleton=True)
    assert container.resolve("service")==2
