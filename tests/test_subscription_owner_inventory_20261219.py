import pytest
from pyweb import billing_subscription_owned_listing as m
from types import SimpleNamespace
from contextlib import nullcontext
def db(rows):
    return SimpleNamespace(transaction=lambda:nullcontext(SimpleNamespace(scalars=lambda q:iter(rows))))
def row(identity="sub_a",status="active"):return SimpleNamespace(id=identity,status=status,event_time=10)

def test_validate_page():
    with pytest.raises(ValueError):m.validate_page("cus_a","",True)

def test_validate_statuses():
    with pytest.raises(ValueError):m.validate_statuses(["unknown"])

def test_subscription_record():
    assert m.subscription_record(row())["id"]=="sub_a"

def test_owned_page():
    assert m.owned_page(db([row(),row("sub_b")]),"cus_a",limit=1)["next_cursor"]=="sub_a"

def test_authorized_page():
    with pytest.raises(PermissionError):m.authorized_page(None,"cus_a",actor=1,authorize=lambda *a:False)

def test_collect_pages():
    assert m.collect_pages(db([row()]),"cus_a",actor=1,authorize=lambda *a:True)["next_cursor"] is None

def test_status_counts():
    assert m.status_counts([{"status":"active"}])=={"active":1}

def test_inventory_report():
    assert m.inventory_report({"items":[],"next_cursor":None})["complete"]

def test_require_complete():
    with pytest.raises(ValueError):m.require_complete({"next_cursor":"sub_a"})

def test_filtered_subscription_router():
    from fastapi import FastAPI,HTTPException
    from fastapi.testclient import TestClient
    from pyweb.database import Database
    from pyweb.billing import Subscription
    database=Database("sqlite://")
    Subscription.__table__.create(database.engine)
    try:
        with database.transaction() as session:
            for identity,customer,status,stamp in (
                ("sub_a","cus_a","active",10),
                ("sub_b","cus_a","canceled",20),
                ("sub_c","cus_b","active",30),
            ):
                session.add(Subscription(id=identity,customer=customer,status=status,event_time=stamp))
        def current_user():
            return {"id":1}
        auth=SimpleNamespace(current_user=current_user,db=database)
        router=m.filtered_subscription_router(auth,lambda u:"cus_a" if u["id"]==1 else None)
        assert {(r.path,method) for r in router.routes for method in r.methods}=={
            ("/billing/subscription-inventory","GET"),
            ("/billing/subscription-inventory/summary","GET"),
        }
        app=FastAPI()
        app.include_router(router)
        with TestClient(app) as client:
            base="/billing/subscription-inventory"
            response=client.get(base,params={"limit":1})
            assert response.status_code==200 and response.headers["Cache-Control"]=="no-store"
            assert response.json()=={"items":[{"id":"sub_a","status":"active","event_time":10}],"next_cursor":"sub_a"}
            assert client.get(base,params={"after":"sub_a"}).json()=={
                "items":[{"id":"sub_b","status":"canceled","event_time":20}],"next_cursor":None}
            assert client.get(base,params={"status":"active"}).json()=={
                "items":[{"id":"sub_a","status":"active","event_time":10}],"next_cursor":None}
            assert client.get(base,params={"status":"invalid"}).status_code==422
            response=client.get(base+"/summary")
            assert response.status_code==200 and response.headers["Cache-Control"]=="no-store"
            assert response.json()=={"total":2,"statuses":{"active":1,"canceled":1},
                "oldest_event_time":10,"latest_event_time":20,"source":"local_projection"}
            app.dependency_overrides[current_user]=lambda:{"id":2}
            assert client.get(base).status_code==404
            assert client.get(base+"/summary").status_code==404
            def denied():
                raise HTTPException(401,"Authentication required")
            app.dependency_overrides[current_user]=denied
            assert client.get(base).status_code==401
            assert client.get(base+"/summary").status_code==401
    finally:
        database.dispose()
