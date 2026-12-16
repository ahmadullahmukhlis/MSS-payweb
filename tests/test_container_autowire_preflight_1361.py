import pytest
from pyweb.container import Container

def test_autowire_preflight_leaves_registry_unchanged():
    c=Container()
    class Service:
        def __init__(self, value:int, /):self.value=value
    with pytest.raises(TypeError):c.autowire(Service)
    assert not c.bound(Service)
    with pytest.raises(TypeError):c.autowire(lambda:1)
    class Valid:
        def __init__(self,value:int):self.value=value
    c.instance(int,7)
    c.autowire(Valid)
    assert c.resolve(Valid).value==7
