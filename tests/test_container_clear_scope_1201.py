from unittest.mock import Mock
import pytest
from pyweb.container import Container

def test_clear_scope_preserves_singletons():
    container=Container()
    factory=Mock(side_effect=lambda c:object())
    container.bind("scoped",factory,scoped=True)
    container.bind("shared",lambda c:object(),singleton=True)
    with pytest.raises(RuntimeError):container.clear_scope()
    with container.scope():
        shared=container.resolve("shared")
        first=container.resolve("scoped")
        assert container.clear_scope()==1
        assert container.resolve("scoped") is not first
        assert container.resolve("shared") is shared
        assert factory.call_count==2
