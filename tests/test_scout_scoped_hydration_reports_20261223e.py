import pytest
from pyweb import scout_hydration as m
from unittest.mock import Mock
@pytest.fixture
def fetch(monkeypatch):
    search=Mock(side_effect=[[{'id':1},{'id':2}],[]])
    monkeypatch.setattr(m,'search_models',search)
    return search

def test_hydration_page_policy(fetch):
    assert m.hydration_page_policy(20,0)=={'limit':20,'offset':0}

def test_hydration_hit_identities(fetch):
    assert m.hydration_hit_identities([{'id':'1'},{'id':'2'}])==(1,2)

def test_hydration_projection_order(fetch):
    assert m.hydration_projection_order([2,1],{1:'a',2:'b'},str.upper)==['B','A']

def test_hydration_search_page(fetch):
    assert m.hydration_search_page(None,None,None,None,'x',scope=Mock(),project=Mock(),limit=2)['next_offset']==2

def test_hydration_search_pages(fetch):
    assert len(list(m.hydration_search_pages(None,None,None,None,'x',scope=Mock(),project=Mock(),max_pages=2)))==2

def test_hydration_collect(fetch):
    assert m.hydration_collect([{'data':[1],'limit':2,'offset':0,'next_offset':2}])['data']==[1]

def test_hydration_search_collect(fetch):
    assert m.hydration_search_collect(None,None,None,None,'x',scope=Mock(),project=Mock(),max_pages=2)['pages']==2

def test_hydration_page_report(fetch):
    assert m.hydration_page_report({'data':[1],'limit':2,'offset':0,'next_offset':2})['returned']==1

def test_hydration_first(fetch):
    assert m.hydration_first(None,None,None,None,'x',scope=Mock(),project=Mock())=={'id':1}

def test_hydration_require_results(fetch):
    with pytest.raises(LookupError):m.hydration_require_results({'data':[]})
