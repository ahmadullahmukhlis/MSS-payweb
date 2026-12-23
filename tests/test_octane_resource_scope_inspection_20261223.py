import pytest
from pyweb.octane_resources import *
from pyweb.octane_resources import _current
@pytest.fixture
def scope():
    s=Resources({'db':1,'cache':2})
    token=_current.set(s)
    try:yield s
    finally:s.closed=True;_current.reset(token)

def test_current_resources(scope):
    assert current_resources() is scope

def test_resource_names(scope):
    assert resource_names()==('db','cache')

def test_has_resource(scope):
    assert has_resource('db') and not has_resource('missing')

def test_resource_many(scope):
    assert resource_many(['db','cache'])=={'db':1,'cache':2}

def test_resource_or(scope):
    assert resource_or('missing',3)==3

def test_resource_count(scope):
    assert resource_count()==2

def test_resource_scope_active(scope):
    assert resource_scope_active()
    scope.closed=True
    assert not resource_scope_active()

def test_resource_dependency(scope):
    assert resource_dependency('cache')()==2

def test_resource_typed(scope):
    assert resource_typed('db',int)==1
    with pytest.raises(TypeError):resource_typed('db',str)

def test_resource_require(scope):
    result=resource_require(['db'])
    with pytest.raises(TypeError):result['db']=3
