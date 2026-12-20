import pytest
from pyweb.database import Database
from pyweb.request_diagnostics import RequestEntry
from pyweb.telescope_slo import request_slo
@pytest.fixture
def db():
    d=Database('sqlite://');RequestEntry.__table__.create(d.engine)
    with d.transaction() as s:
        for i,(method,status,ms,incomplete,stamp,route) in enumerate([('GET',200,100,False,100,'/x'),('GET',500,100,False,100,'/x'),('POST',200,600,False,100,'/x'),('GET',200,100,True,100,'/x'),('GET',200,100,False,40,'/x'),('GET',200,100,False,101,'/x'),('GET',200,100,False,100,'/y')]):
            s.add(RequestEntry(request_id=str(i),method=method,status=status,duration_ms=ms,incomplete=incomplete,recorded=stamp,route=route,queries=0))
    yield d
    d.engine.dispose()
def run(db,**kw):
    opts=dict(route='/x',now=100,minutes=1);opts.update(kw)
    return request_slo(db,**opts)

def test_time_scope(db):
    assert run(db)['samples']==4

def test_bad_count(db):
    assert run(db)['bad']==3

def test_good_count(db):
    assert run(db)['good']==1

def test_method_filter(db):
    assert run(db,method='GET')['samples']==3

def test_post_filter(db):
    assert run(db,method='POST')['bad']==1

def test_minimum_samples(db):
    assert run(db,minimum_samples=5)['met'] is None

def test_target_met(db):
    assert run(db,target_basis_points=2500)['met']

def test_basis_points(db):
    assert run(db)['success_basis_points']==2500

def test_empty(db):
    assert run(db,route='/missing')['met'] is None

def test_invalid_method(db):
    with pytest.raises(ValueError): run(db,method='BAD')
