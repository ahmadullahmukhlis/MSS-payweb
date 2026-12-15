from pyweb.container import Container
from unittest.mock import Mock

def test_instance_if_preserves_existing_registration():
    c=Container()
    assert c.instance_if("config",None)
    assert not c.instance_if("config",42)
    assert c.resolve("config") is None
    factory=Mock(return_value=7)
    c.bind("factory",factory)
    assert not c.instance_if("factory",9)
    factory.assert_not_called()
    assert c.resolve("factory")==7
