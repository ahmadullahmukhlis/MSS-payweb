from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.auth import Auth
from pyweb.database import Database
from pyweb.billing import Subscription
from pyweb.billing_subscription_cancellation_policy import cancellation_router
def test_cancel():
    db=Database("sqlite://")
    Subscription.__table__.create(db.engine)
    with db.transaction() as s:s.add(Subscription(id="sub_a",customer="cus_a",status="active",event_time=1))
    auth=Auth(db)
    calls=[]
    class Checkout:
        def cancel(self,i):calls.append(i);return "active"
    app=FastAPI()
    app.include_router(cancellation_router(auth,Checkout(),lambda u:"cus_b",lambda u,row:True))
    app.dependency_overrides[auth.current_user]=lambda:{"id":1}
    assert TestClient(app).post("/billing/subscriptions/sub_a/cancel").status_code==404
    assert not calls
