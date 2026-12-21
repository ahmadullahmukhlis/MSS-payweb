from pyweb.container import Container
import pytest

@pytest.fixture
def c():
    c=Container();c.instance('config',{});c.singleton('db',lambda _:object());c.scoped('request',lambda _:object());c.transient('job',lambda _:object());return c

def test_binding_count(c):
    assert c.binding_count()==4

def test_resolved_count(c):
    assert c.resolved_count()==1

def test_lifetime_counts(c):
    assert c.lifetime_counts()=={'instance':1,'singleton':1,'scoped':1,'transient':1}

def test_scope_keys(c):
    assert not c.in_scope()

def test_scope_count(c):
    assert not c.in_scope()

def test_resolution_stack(c):
    assert c.resolution_stack()==()

def test_is_resolving(c):
    assert not c.is_resolving('db')

def test_unbound_keys(c):
    assert c.unbound_keys(['db','missing'])==('missing',)

def test_reusable_keys(c):
    assert c.reusable_keys()==('db','request','config')

def test_resolution_status(c):
    assert c.resolution_status(['db','missing'])=={'db':{'bound':True,'lifetime':'singleton','resolved':False},'missing':{'bound':False,'lifetime':None,'resolved':False}}

def test_scope_inventory(c):
    with pytest.raises(RuntimeError): c.scope_keys()
    with c.scope():
        assert c.scope_count()==0
        c.resolve('request')
        assert c.scope_keys()==('request',) and c.scope_count()==1
        c.bind('request',lambda _:object(),scoped=True)
        assert c.scope_count()==0

def test_active_factory_stack(c):
    c.bind('probe',lambda current: (current.resolution_stack(),current.is_resolving('probe')))
    assert c.resolve('probe')==(('probe',),True)
    assert c.resolution_stack()==()
