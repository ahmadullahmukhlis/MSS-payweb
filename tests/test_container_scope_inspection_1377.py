from pyweb.container import Container
import pytest

def test_scope_inspection_restores_nested_context():
    c=Container()
    assert not c.in_scope()
    with c.scope():
        assert c.in_scope()
        with pytest.raises(RuntimeError):
            with c.scope():
                assert c.in_scope()
                raise RuntimeError("failure")
        assert c.in_scope()
    assert not c.in_scope()
