import pytest
from pyweb.container import Container


@pytest.mark.parametrize("lifetime",["singleton","scoped","transient"])
def test_deferred_factory_values_are_not_cached(lifetime):
    container=Container()
    def values():yield 1
    async def async_values():yield 1
    generator=values()
    options={"singleton":lifetime=="singleton","scoped":lifetime=="scoped"}
    with container.scope():
        for callback in (lambda current:generator,lambda current:async_values()):
            container.bind("service",callback,**options)
            with pytest.raises(TypeError,match="Dependency factories must return completed values"):
                container.resolve("service")
            assert not container.resolved("service")
        assert generator.gi_frame is None
        container.bind("service",lambda current:7,**options)
        assert container.resolve("service")==7
