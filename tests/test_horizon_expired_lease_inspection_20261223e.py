import pytest
from pyweb import horizon_expired_leases as m
@pytest.fixture
def page():return {'jobs':[{'id':1,'name':'mail','attempts':2,'expired_seconds':60},{'id':2,'name':'mail','attempts':1,'expired_seconds':10}],'next_after':2}

def test_lease_page_validate(page):
    assert m.lease_page_validate(page)==page

def test_lease_page_counts(page):
    assert m.lease_page_counts(page)=={'mail':2}

def test_lease_page_oldest(page):
    assert m.lease_page_oldest(page)==60

def test_lease_page_aged(page):
    assert m.lease_page_aged(page,30)[0]['id']==1

def test_lease_page_attempts(page):
    assert len(m.lease_page_attempts(page,2))==1

def test_lease_pages(page):
    with pytest.raises(ValueError):list(m.lease_pages(None,None,[],None,max_pages=0))

def test_lease_snapshot(page):
    assert m.lease_snapshot([page,{'jobs':[],'next_after':None}])['complete']

def test_collect_expired_leases(page):
    with pytest.raises(ValueError):m.collect_expired_leases(None,None,[],None,max_pages=0)

def test_lease_snapshot_report(page):
    assert m.lease_snapshot_report(m.lease_snapshot([page]))['oldest_seconds']==60

def test_require_lease_health(page):
    with pytest.raises(RuntimeError):m.require_lease_health(m.lease_snapshot([page]))
