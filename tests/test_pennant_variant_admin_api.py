import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.pennant import Features,Feature
from pyweb.persistent_feature_assignments import FeatureAssignment
from pyweb.pennant_variant_assignments import PersistentExperiment,VariantAssignment,AssignmentState
from pyweb.pennant_variant_admin_api import variant_admin_router

ROOT="/features/admin/variants"
A={"variant":"control","expires":None}
B={"variant":"new","expires":100}
def row(s="alice",before=None,after=A):
    return {"subject":s,"expected":before,"replacement":after}

@pytest.fixture
def setup():
    db=Database("sqlite://")
    for model in (FeatureAssignment,VariantAssignment):model.__table__.create(db.engine)
    exp=PersistentExperiment(Features(db,{"f":Feature(10000)}),"f",{"control":5000,"new":5000},control="control")
    denied=set()
    app=FastAPI()
    app.include_router(variant_admin_router(exp,lambda:1,lambda a,ns,n,s,op,v:(s,op) not in denied))
    with TestClient(app) as client:yield client,exp,denied
    db.engine.dispose()

def review(c,rows):return c.post(ROOT+"/review",json={"changes":rows})
def apply(c,rows,digest,confirmed=True):
    return c.post(ROOT+"/apply",json={"changes":rows,"digest":digest,"confirmed":confirmed})
def inventory(c,*subjects):return c.post(ROOT+"/inventory",json={"subjects":subjects})

def test_inventory_absent(setup):
    c,e,_=setup
    assert inventory(c,"alice").json()=={"items":{"alice":None}}

def test_preview_nonmutating(setup):
    c,e,_=setup
    r=review(c,[row()])
    assert r.json()["ready"] and r.headers["Cache-Control"]=="private, no-store"
    assert inventory(c,"alice").json()["items"]["alice"] is None

def test_create_and_read(setup):
    c,e,_=setup;rows=[row()]
    assert apply(c,rows,review(c,rows).json()["digest"]).json()=={"changed":1}
    assert inventory(c,"alice").json()["items"]["alice"]==A

def test_replace_and_remove(setup):
    c,e,_=setup
    e.compare_assignments([("alice",None,AssignmentState("control"))],actor=1,authorize=lambda *a:True)
    for rows in ([row(before=A,after=B)],[row(before=B,after=None)]):
        assert apply(c,rows,review(c,rows).json()["digest"]).status_code==200
    assert inventory(c,"alice").json()["items"]["alice"] is None

def test_atomic_stale_conflict(setup):
    c,e,_=setup;rows=[row("alice"),row("zoe")]
    d=review(c,rows).json()["digest"]
    e.compare_assignments([("zoe",None,AssignmentState("new"))],actor=1,authorize=lambda *a:True)
    assert apply(c,rows,d).status_code==409
    assert inventory(c,"alice").json()["items"]["alice"] is None

def test_inventory_policy(setup):
    c,e,d=setup;d.add(("alice","read"))
    assert inventory(c,"alice").status_code==403
    assert review(c,[row()]).status_code==403

def test_apply_policy_rechecked(setup):
    c,e,d=setup;rows=[row()]
    digest=review(c,rows).json()["digest"];d.add(("alice","change"))
    assert apply(c,rows,digest).status_code==403

def test_confirmation(setup):
    c,e,_=setup;rows=[row()]
    d=review(c,rows).json()["digest"]
    assert apply(c,rows,d,False).status_code==403
    assert apply(c,rows,d,1).status_code==422

def test_digest_mismatch(setup):
    c,e,_=setup
    assert apply(c,[row()],"0"*64).status_code==422

def test_validation(setup):
    c,e,_=setup
    for rows in ([],[row(),row()],[row(after={"variant":"missing"})],[row(after=None)],[row(after={"variant":"new","expires":True})]):
        assert review(c,rows).status_code==422
