from pyweb import database_projection_cardinality as m
import pytest
@pytest.fixture
def q(monkeypatch):
    rows=[{'a':1,'b':1,'v':'x'},{'a':1,'b':2,'v':'y'}]
    def project(query,columns,**opts): return [{k:r[k] for k in columns} for r in rows]
    monkeypatch.setattr(m,'project',project)
    return object()
cols=['a','b','v']

def test_projection_composite_keys(q):
    assert m.projection_composite_keys(q,cols,keys=['a','b'])==((1,1),(1,2))

def test_projection_composite_index(q):
    assert m.projection_composite_index(q,['v'],keys=['a','b'])[(1,2)]['v']=='y'

def test_projection_require_composite_keys(q):
    assert len(m.projection_require_composite_keys(q,['v'],keys=['a','b'],expected=[(1,1),(1,2)]))==2

def test_projection_composite_groups(q):
    assert len(m.projection_composite_groups(q,cols,keys=['a'])[(1,)])==2

def test_projection_composite_group_sizes(q):
    assert m.projection_composite_group_sizes(q,cols,keys=['a'])=={(1,):2}

def test_projection_require_group_contract(q):
    assert len(m.projection_require_group_contract(q,cols,keys=['a'],expected={(1,):2}))==1

def test_projection_require_types(q):
    assert len(m.projection_require_types(q,cols,types={'a':int,'v':str}))==2

def test_projection_require_sequence(q):
    assert len(m.projection_require_sequence(q,['b'],expected=[{'b':1},{'b':2}]))==2

def test_projection_composite_report(q):
    assert m.projection_composite_report(q,cols,keys=['a'])['duplicates']==((1,),)

def test_projection_require_no_null_fields(q):
    assert len(m.projection_require_no_null_fields(q,cols,fields=['v']))==2

def test_duplicate_composite(q):
    with pytest.raises(m.CardinalityError): m.projection_composite_index(q,['b','v'],keys=['a'])
