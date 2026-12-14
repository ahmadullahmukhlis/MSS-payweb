from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.auth import Auth
from pyweb.database import Database
from pyweb.billing import Subscription
from pyweb.billing_subscription_owned_listing import subscription_router
def test_listing():
    db=Database("sqlite://")
    Subscription.__table__.create(db.engine)
    with db.transaction() as s:
        s.add_all([Subscription(id="sub_a",customer="cus_a",status="active",event_time=1),Subscription(id="sub_b",customer="cus_b",status="active",event_time=1)])
    auth=Auth(db)
    app=FastAPI()
    app.include_router(subscription_router(auth,lambda u:"cus_a"))
    app.dependency_overrides[auth.current_user]=lambda:{"id":1}
    assert [x["id"] for x in TestClient(app).get("/billing/subscriptions").json()["items"]]==["sub_a"]
