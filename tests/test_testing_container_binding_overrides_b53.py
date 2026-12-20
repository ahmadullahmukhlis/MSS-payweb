import pytest
from pyweb.container import Container
from pyweb.testing_container_binding_overrides import override_bindings as override

def test_instance():
    c=Container();c.instance('a',1)
    with override(c,{'a':2}):assert c.resolve('a')==2
    assert c.resolve('a')==1

def test_new():
    c=Container()
    with override(c,{'a':1}):assert c.bound('a')
    assert not c.bound('a')

def test_factory():
    c=Container();c.bind('a',lambda _:1)
    with override(c,{'a':2}):c.bind('a',lambda _:3)
    assert c.resolve('a')==1

def test_singleton():
    c=Container();c.singleton('a',lambda _:object());old=c.resolve('a')
    with override(c,{'a':2}):c.unbind('a')
    assert c.resolve('a') is old

def test_scope():
    c=Container();c.scoped('a',lambda _:object())
    with c.scope():
        old=c.resolve('a')
        with override(c,{'a':2}):c.unbind('a')
        assert c.resolve('a') is old

def test_nested():
    c=Container()
    with override(c,{'a':1}):
        with override(c,{'a':2}):assert c.resolve('a')==2
        assert c.resolve('a')==1
    assert not c.bound('a')

def test_exception():
    c=Container()
    with pytest.raises(RuntimeError):
        with override(c,{'a':1}):raise RuntimeError()
    assert not c.bound('a')

def test_unrelated():
    c=Container()
    with override(c,{'a':1}):c.instance('b',2)
    assert c.resolve('b')==2

def test_bound():
    with pytest.raises(ValueError):
        with override(Container(),{str(i):i for i in range(101)}):pass

def test_mapping():
    with pytest.raises(ValueError):
        with override(Container(),[]):pass
