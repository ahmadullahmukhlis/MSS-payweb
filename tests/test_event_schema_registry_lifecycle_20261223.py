import pytest
from pyweb.event_schema_versions import EventSchemaVersions
@pytest.fixture
def v():
    r=EventSchemaVersions()
    r.register_chain("order",1,[lambda p:{**p,"a":1},lambda p:{**p,"b":2}])
    return r

def test_count(v):
    assert v.count()==2

def test_transform_for(v):
    assert v.transform_for('order',1)({})=={'a':1}

def test_replace(v):
    v.replace('order',1,lambda p:{'new':1})
    assert v.upgrade('order',{},1,2)=={'new':1}

def test_register_many(v):
    assert v.register_many([('other',1,lambda p:p)])==1

def test_select(v):
    assert v.select(['order']).count()==2

def test_versions(v):
    assert v.versions('order')==(1,2,3)

def test_gaps(v):
    v.register('order',4,lambda p:p)
    assert v.gaps('order')==(3,)

def test_upgrade_trace(v):
    assert v.upgrade_trace('order',{},1,3)[-1]=={'version':3,'payload':{'a':1,'b':2}}

def test_require_contiguous(v):
    assert v.require_contiguous('order') is v

def test_unregister_many(v):
    assert v.unregister_many([('order',1),('order',3)])==1
