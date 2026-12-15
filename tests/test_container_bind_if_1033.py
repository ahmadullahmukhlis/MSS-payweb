from unittest.mock import Mock
from pyweb.container import Container

def test_conditional_default_registration():
    c=Container()
    factory=Mock(return_value=object())
    assert c.bind_if("service",factory,singleton=True)
    value=c.resolve("service")
    alternate=Mock()
    assert not c.bind_if("service",alternate)
    assert c.resolve("service") is value
    alternate.assert_not_called()
    c.instance("explicit",None)
    assert not c.bind_if("explicit",alternate)
    assert c.resolve("explicit") is None
