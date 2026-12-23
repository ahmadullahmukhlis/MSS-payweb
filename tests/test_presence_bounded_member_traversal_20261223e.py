import pytest
from pyweb import reverb_member_pages as m
@pytest.fixture
def page():return {'members':['a','b'],'next_after':'b'}

def test_presence_page_validate(page):
    assert m.presence_page_validate(page)==page

def test_presence_page_complete(page):
    assert not m.presence_page_complete(page)

def test_presence_page_count(page):
    assert m.presence_page_count(page)==2

def test_presence_page_contains(page):
    assert m.presence_page_contains(page,'a')

def test_presence_pages(page):
    with pytest.raises(ValueError):list(m.presence_pages(None,None,'x','u',max_pages=0))

def test_presence_snapshot(page):
    assert m.presence_snapshot([page,{'members':['c'],'next_after':None}])['members']==('a','b','c')

def test_collect_presence(page):
    with pytest.raises(ValueError):m.collect_presence(None,None,'x','u',max_pages=0)

def test_require_complete_presence(page):
    with pytest.raises(RuntimeError):m.require_complete_presence(m.presence_snapshot([page]))

def test_presence_snapshot_changes(page):
    a=m.presence_snapshot([{'members':['a'],'next_after':None}]);b=m.presence_snapshot([{'members':['b'],'next_after':None}]);assert m.presence_snapshot_changes(a,b)['joined']==('b',)

def test_presence_require_member(page):
    with pytest.raises(ValueError):m.presence_require_member(None,None,'x','u','')
