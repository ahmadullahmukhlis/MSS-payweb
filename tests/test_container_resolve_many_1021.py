import pytest
from unittest.mock import Mock
from pyweb.container import Container

def test_resolve_many_preflights_registration_and_preserves_order():
    c=Container()
    factory=Mock(return_value=42)
    c.bind("a",factory,singleton=True)
    c.instance("b",None)
    with pytest.raises(KeyError):c.resolve_many(["a","missing"])
    factory.assert_not_called()
    assert list(c.resolve_many(["b","a"]).items())==[("b",None),("a",42)]
    assert c.resolve_many(["a"])=={"a":42}
    factory.assert_called_once()
    with pytest.raises(ValueError):c.resolve_many(["a","a"])
