import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.telescope_burn_monitor import BurnWindow,RouteBurnMonitor
from test_telescope_slo_b45 import db

P={"actor":"u","authorize":lambda *a:True,"now":100}
def monitor(db,**options):
    return RouteBurnMonitor(db,{"fast":BurnWindow(1,2,threshold=10)},**options)

def test_both_windows(db):
    row=monitor(db).report(["/x"],**P)["routes"]["/x"]["fast"]
    assert row["short"]["samples"]==4 and row["long"]["samples"]==5
    assert row["short"]["bad"]==3 and row["long"]["bad"]==3
    assert row["state"]=="breached"

def test_method_filter(db):
    row=monitor(db).report(["/x"],method="POST",**P)["routes"]["/x"]["fast"]
    assert row["short"]["samples"]==1 and row["short"]["bad"]==1

def test_empty(db):
    row=monitor(db).report(["/missing"],**P)["routes"]["/missing"]["fast"]
    assert row["state"]=="insufficient-data" and row["short"]["burn_rate"] is None

def test_minimum_samples(db):
    m=RouteBurnMonitor(db,{"fast":BurnWindow(1,2,minimum_long=6)})
    assert m.report(["/x"],**P)["routes"]["/x"]["fast"]["state"]=="insufficient-data"

def test_both_required(db):
    m=RouteBurnMonitor(db,{"fast":BurnWindow(1,2,threshold=70)})
    row=m.report(["/x"],**P)["routes"]["/x"]["fast"]
    assert row["short"]["breached"] and not row["long"]["breached"] and row["state"]=="normal"

def test_summary(db):
    row=monitor(db).summary(["/x","/y","/missing"],**P)
    assert row["states"]=={"breached":1,"normal":1,"insufficient-data":1}
    assert row["alerts"]==({"route":"/x","policy":"fast"},)

def test_gate(db):
    m=monitor(db)
    assert m.require_normal(["/y"],**P)["states"]["normal"]==1
    with pytest.raises(RuntimeError):m.require_normal(["/x"],**P)

def test_full_authorization(db):
    m=monitor(db)
    def forbidden():pytest.fail("Query before policy")
    m.db.transaction=forbidden
    with pytest.raises(PermissionError):m.report(["/x","/y"],actor="u",authorize=lambda a,r:r=="/x",now=100)

def test_validation(db):
    with pytest.raises(ValueError):BurnWindow(10,5)
    with pytest.raises(ValueError):monitor(db,target_basis_points=10000)
    with pytest.raises(ValueError):monitor(db).report(["/x","/x"],**P)

def test_private_http(db):
    # Use an independent in-memory DB fixture only for route policy tests,
    # avoiding SQLite cross-thread connection assumptions.
    app=FastAPI()
    app.include_router(monitor(db).router(lambda:"u",lambda *a:False))
    with TestClient(app) as c:
        assert c.get("/telescope/burn-rates",params={"route":"/x"}).status_code==403
        assert c.get("/telescope/burn-rates",params={"route":"/x"}).headers["cache-control"]=="private, no-store"
