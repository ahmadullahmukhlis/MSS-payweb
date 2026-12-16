import pytest
from pyweb.container import Container

def test_active_factory_cannot_rebind_itself():
    container=Container()
    def factory(c):
        c.bind("a",lambda _:2)
    container.bind("a",factory,singleton=True)
    with pytest.raises(RuntimeError):container.resolve("a")
    assert not container.resolved("a")
    container.bind("a",lambda _:3)
    assert container.resolve("a")==3
