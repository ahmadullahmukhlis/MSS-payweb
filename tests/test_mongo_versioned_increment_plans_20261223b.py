import pytest
from pyweb import mongo_increment as m
from pyweb.mongo_store import Documents
from unittest.mock import Mock
@pytest.fixture
def s():
    d=object.__new__(Documents);d.fields=frozenset({'count','total'});d.tenant='test';d.collection=Mock()
    d.collection.update_one.return_value.matched_count=1
    return d

def test_increment_value(s):
    with pytest.raises(ValueError):m.increment_value(True)

def test_increment_changes(s):
    assert m.increment_changes(s,{'count':2},allowed={'count'})=={'count':2}

def test_increment_plan(s):
    assert m.increment_plan(s,'one',1,{'count':2},allowed={'count'})['update']=={'$inc':{'count':2,'version':1}}

def test_increment_fields(s):
    assert m.increment_fields(s,{'count':2},allowed={'count'})==('count',)

def test_increment_merge(s):
    assert m.increment_merge(s,{'count':2},{'count':3},allowed={'count'})=={'count':5}

def test_increment_reverse(s):
    assert m.increment_reverse(s,{'count':2},allowed={'count'})=={'count':-2}

def test_increment_preview(s):
    assert m.increment_preview(s,{'count':3},{'count':2},allowed={'count'})=={'count':5}

def test_increment_digest(s):
    assert len(m.increment_digest(s,'one',1,{'count':2},allowed={'count'}))==64

def test_increment_confirmed(s):
    d=m.increment_digest(s,'one',1,{'count':2},allowed={'count'})
    assert m.increment_confirmed(s,'one',1,{'count':2},allowed={'count'},expected=d)

def test_increment_or_fail(s):
    assert m.increment_or_fail(s,'one',1,{'count':2},allowed={'count'})==2
