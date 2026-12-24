import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.auth import Auth
from pyweb.database import Database
from pyweb.billing import Subscription
from pyweb.billing_subscription_owned_listing import subscription_status_summary,filtered_subscription_router

@pytest.fixture
def db(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"billing.db"))
    Subscription.__table__.create(db.engine)
    with db.transaction() as s:
        for id,customer,status,stamp in [("sub_a","cus_a","active",1),("sub_b","cus_a","active",3),
            ("sub_c","cus_a","past_due",2),("sub_d","cus_b","active",100)]:
            s.add(Subscription(id=id,customer=customer,status=status,event_time=stamp))
    yield db
    db.engine.dispose()

def test_summary_is_owner_scoped(db):
    assert subscription_status_summary(db,"cus_a")=={"total":3,"statuses":{"active":2,"past_due":1},
        "oldest_event_time":1,"latest_event_time":3,"source":"local_projection"}
    assert subscription_status_summary(db,"cus_empty")["latest_event_time"] is None
    assert subscription_status_summary(db,"cus_empty")["total"]==0

def test_route_and_cache_policy(db):
    auth=Auth(db)
    app=FastAPI()
    app.include_router(filtered_subscription_router(auth,lambda user:"cus_a"))
    app.dependency_overrides[auth.current_user]=lambda:{"id":1}
    with TestClient(app) as client:
        response=client.get("/billing/subscription-inventory/summary")
        assert response.status_code==200
        assert response.headers["cache-control"]=="no-store"
        assert response.json()==subscription_status_summary(db,"cus_a")

def test_corrupt_projection_fails_closed(db):
    with db.transaction() as s:s.get(Subscription,"sub_a").status="invalid"
    with pytest.raises(ValueError):subscription_status_summary(db,"cus_a")

def test_missing_principal_does_not_resolve_customer(db):
    auth=Auth(db)
    app=FastAPI()
    app.include_router(filtered_subscription_router(auth,lambda user:pytest.fail("resolved")))
    app.dependency_overrides[auth.current_user]=lambda:None
    with TestClient(app) as client:
        assert client.get("/billing/subscription-inventory/summary").status_code==404
