from unittest.mock import Mock
import pytest
from pyweb.container import Container

def test_binding_lifetime_does_not_resolve():
    container=Container()
    factory=Mock()
    container.bind("worker",factory,scoped=True)
    container.instance("value",None)
    assert container.lifetime("worker")=="scoped"
    assert container.lifetime("value")=="instance"
    with pytest.raises(KeyError):container.lifetime("missing")
    factory.assert_not_called()
