from unittest.mock import Mock
from pyweb.container import Container

def test_inventory_does_not_resolve_factories():
    c=Container()
    factory=Mock(return_value=object())
    c.bind("service",factory,singleton=True)
    c.instance("config",None)
    assert set(c.keys())=={"service","config"}
    factory.assert_not_called()
    c.resolve("service")
    assert len(c.keys())==2
    c.unbind("service")
    assert c.keys()==("config",)
