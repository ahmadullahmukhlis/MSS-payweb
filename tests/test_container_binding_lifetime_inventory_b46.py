import pytest
from pyweb.container import Container
from pyweb.container_binding_lifetime_inventory import binding_inventory
def setup():
    c=Container();c.bind('a',lambda _:1,singleton=True);c.bind('b',lambda _:2,scoped=True);c.bind('c',lambda _:3);c.instance('d',4)
    return c

def test_order():
    assert [r['key'] for r in binding_inventory(setup())]==['a','b','c','d']

def test_singleton():
    c=setup();c.resolve('a');assert binding_inventory(c,lifetime='singleton')[0]['initialized']

def test_scoped():
    c=setup()
    with c.scope():
        c.resolve('b');assert binding_inventory(c,lifetime='scoped')[0]['initialized']

def test_scope_exit():
    c=setup()
    with c.scope():c.resolve('b')
    assert not binding_inventory(c,lifetime='scoped')[0]['initialized']

def test_transient():
    c=setup();c.resolve('c');assert not binding_inventory(c,lifetime='transient')[0]['initialized']

def test_instance():
    assert binding_inventory(setup(),lifetime='instance')[0]['initialized']

def test_uninitialized():
    assert [r['key'] for r in binding_inventory(setup(),initialized=False)]==['a','b','c']

def test_no_factory():
    c=Container();c.bind('a',lambda _:pytest.fail('resolve'));assert len(binding_inventory(c))==1

def test_invalid_lifetime():
    with pytest.raises(ValueError):binding_inventory(setup(),lifetime='bad')

def test_invalid_filter():
    with pytest.raises(ValueError):binding_inventory(setup(),initialized=1)
