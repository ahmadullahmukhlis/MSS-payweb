import pytest
from pyweb.container import Container


def test_scoped_sync_callbacks_cannot_return_lazy_generators():
    container=Container()
    def values():
        yield 7
    async def async_values():
        yield 7
    generator=values()
    for callback in (lambda:generator,async_values):
        with pytest.raises(TypeError,match="Expected completed scoped callback"):
            container.call_in_scope(callback)
        assert not container.in_scope()
    assert generator.gi_frame is None
    assert container.call_in_scope(lambda:7)==7
    assert not container.in_scope()
