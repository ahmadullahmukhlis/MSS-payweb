import pytest
from pyweb.container import Container

def test_invalid_lifetime_does_not_replace_binding():
    c=Container()
    c.bind("service",lambda _:1)
    for flags in ({"singleton":"false"},{"scoped":1},{"singleton":True,"scoped":True}):
        with pytest.raises(ValueError):c.bind("service",lambda _:2,**flags)
        assert c.resolve("service")==1
    assert c.lifetime("service")=="transient"
