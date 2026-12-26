import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.pennant import Features,Feature
from pyweb.persistent_feature_assignments import Assignments,FeatureAssignment
from pyweb.pennant_review_api import assignment_review_router

ROOT="/features/admin/assignment-plan"
def row(name="reports",subject="alice",expected=None,replacement=True):
    return dict(feature=name,subject=subject,expected=expected,replacement=replacement)

@pytest.fixture
def setup():
    db=Database("sqlite://")
    FeatureAssignment.__table__.create(db.engine)
    f=Features(db,{"reports":Feature(),"billing":Feature()})
    denied=set()
    app=FastAPI()
    app.include_router(assignment_review_router(f,lambda:1,lambda u,a,n,s,e:(a,s) not in denied))
    with TestClient(app) as c:yield c,Assignments(db),denied
    db.engine.dispose()

def review(c,rows):
    return c.post(ROOT+"/review",json={"changes":rows})

def apply(c,rows,digest,confirmed=True):
    return c.post(ROOT+"/apply",json={"changes":rows,"digest":digest,"confirmed":confirmed})

def test_preview_absent(setup):
    c,a,_=setup
    r=review(c,[row()])
    assert r.status_code==200 and r.json()["changes"][0]["current"] is None
    assert r.headers["Cache-Control"]=="private, no-store"
    assert a.get_many("alice",["reports"])=={}

def test_create(setup):
    c,a,_=setup;rows=[row()]
    assert apply(c,rows,review(c,rows).json()["digest"]).json()=={"changed":1}
    assert a.get_many("alice",["reports"])=={"reports":True}

def test_disabled_distinct_from_absent(setup):
    c,a,_=setup;a.set("reports","alice",False)
    assert not review(c,[row()]).json()["ready"]

def test_clear(setup):
    c,a,_=setup;a.set("reports","alice",True)
    rows=[row(expected=True,replacement=None)]
    assert apply(c,rows,review(c,rows).json()["digest"]).status_code==200
    assert a.get_many("alice",["reports"])=={}

def test_atomic_conflict(setup):
    c,a,_=setup;rows=[row("billing"),row()]
    d=review(c,rows).json()["digest"]
    a.set("reports","alice",False)
    assert apply(c,rows,d).status_code==409
    assert a.get_many("alice",["billing"])=={}

def test_inventory_required(setup):
    c,a,d=setup;d.add(("inventory","alice"))
    assert review(c,[row()]).status_code==403

def test_apply_reauthorization(setup):
    c,a,d=setup;rows=[row()]
    digest=review(c,rows).json()["digest"];d.add(("change","alice"))
    assert apply(c,rows,digest).status_code==403
    assert a.get_many("alice",["reports"])=={}

def test_confirmation(setup):
    c,a,_=setup;rows=[row()]
    d=review(c,rows).json()["digest"]
    assert apply(c,rows,d,False).status_code==403
    assert apply(c,rows,d,1).status_code==422

def test_digest(setup):
    c,a,_=setup;rows=[row()]
    assert apply(c,rows,"0"*64).status_code==422

def test_strict_selection(setup):
    c,a,_=setup
    for rows in ([],[row(),row()],[row(expected=0)],[row("unknown")]):
        assert review(c,rows).status_code==422
