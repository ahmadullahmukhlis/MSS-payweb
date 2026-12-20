import pytest
from pyweb.collection_keyed_change_set import keyed_changes
def run(before,after,**kwargs):
    return keyed_changes(before,after,identity='id',fields=['name'],**kwargs)
def row(key,name='a'):
    return {'id':key,'name':name}

def test_created():
    assert run([], [row(1)])['created']==[1]

def test_deleted():
    assert run([row(1)],[])['deleted']==[1]

def test_unchanged():
    assert run([row(1)],[row(1)])['unchanged']==[1]

def test_updated_fields():
    assert run([row(1)],[row(1,'b')])['updated']==[{'identity':1,'fields':('name',)}]

def test_untracked_fields_ignored():
    assert run([row(1)],[dict(row(1),secret='x')])['unchanged']==[1]

def test_order():
    assert run([],[row(2),row(1)])['created']==[2,1]

def test_duplicate_identity():
    with pytest.raises(ValueError): run([row(1),row(1)],[])

def test_missing_comparison_field():
    with pytest.raises(ValueError): run([{'id':1}],[])

def test_boolean_identity():
    with pytest.raises(ValueError): run([row(True)],[])

def test_record_budget():
    with pytest.raises(ValueError): run([],[row(1),row(2)],maximum=1)
