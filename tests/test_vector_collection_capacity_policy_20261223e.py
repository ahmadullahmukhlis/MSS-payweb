import pytest
from pyweb import ai_vector_collection_inventory as m
@pytest.fixture
def counts():return {'a':4,'b':2}

def test_collection_scope(counts):
    assert m.collection_scope(['a','b'])==('a','b')

def test_authorized_collection_scope(counts):
    with pytest.raises(PermissionError):m.authorized_collection_scope(['a'],actor=1,authorize=lambda *a:False)

def test_authorized_collection_inventory(counts):
    with pytest.raises(PermissionError):m.authorized_collection_inventory(None,['a'],actor=None,authorize=lambda *a:True)

def test_collection_limits(counts):
    assert m.collection_limits(counts,{'a':5,'b':5})['a']==5

def test_collection_headroom(counts):
    assert m.collection_headroom(counts,{'a':3,'b':4})=={'a':0,'b':2}

def test_collection_over_capacity(counts):
    assert m.collection_over_capacity(counts,{'a':3,'b':4})=={'a':1}

def test_collection_require_capacity(counts):
    with pytest.raises(ValueError):m.collection_require_capacity(counts,{'a':3,'b':4})

def test_collection_projected_counts(counts):
    assert m.collection_projected_counts(counts,{'a':1})=={'a':5,'b':2}

def test_collection_admit_additions(counts):
    with pytest.raises(ValueError):m.collection_admit_additions(counts,{'a':5,'b':4},{'a':2})

def test_collection_capacity_report(counts):
    assert m.collection_capacity_report(counts,{'a':5,'b':4})['total']==6
