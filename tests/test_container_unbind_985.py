import pytest
from pyweb.container import Container

def test_unbind_and_rebind_scoped():
    c=Container()
    c.bind("x",lambda _:object(),scoped=True)
    with c.scope():
        first=c.resolve("x")
        assert c.unbind("x")
        assert not c.bound("x")
        with pytest.raises(KeyError):c.resolve("x")
        c.bind("x",lambda _:object(),scoped=True)
        assert c.resolve("x") is not first
    assert not c.unbind("missing")

def test_cannot_unbind_during_resolution():
    c=Container()
    c.bind("x",lambda container:container.unbind("x"))
    with pytest.raises(RuntimeError):c.resolve("x")
