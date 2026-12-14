import pytest
from pyweb.container import Container
from pyweb.testing_container_binding_overrides import override_bindings
def test_override():
    c=Container()
    c.instance("service","original")
    with pytest.raises(ValueError):
        with override_bindings(c,{"service":"fake","extra":1}):
            assert c.resolve("service")=="fake"
            raise ValueError()
    assert c.resolve("service")=="original"
    with pytest.raises(KeyError):c.resolve("extra")
