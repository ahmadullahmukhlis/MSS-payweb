import pytest
from pyweb.container import Container

def test_lifetime():
    c=Container()
    c.bind("db",lambda c:object(),singleton=True)
    c.bind("request",lambda c:object(),scoped=True)
    c.instance("config",{})
    assert c.lifetime("db")=="singleton"
    assert c.lifetime("request")=="scoped"
    assert c.lifetime("config")=="instance"
    assert not c.resolved("db")
    with pytest.raises(KeyError):c.lifetime("unknown")
