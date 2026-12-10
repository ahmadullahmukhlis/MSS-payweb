from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.auth import Auth
from pyweb.database import Database
from pyweb.billing_checkout_owned_customer_route import checkout_router
def test_checkout():
    auth=Auth(Database("sqlite://"))
    class Checkout:
        def create(self,plan,customer,key):return {"id":customer,"url":"https://checkout.example.org"}
    app=FastAPI()
    app.include_router(checkout_router(auth,Checkout(),lambda u:"cus_owned",lambda u,p:p=="basic"))
    app.dependency_overrides[auth.current_user]=lambda:{"id":1}
    c=TestClient(app)
    assert c.post("/billing/checkout",json={"plan":"other","request_id":"a"*16}).status_code==403
    assert c.post("/billing/checkout",json={"plan":"basic","request_id":"a"*16}).json()["id"]=="cus_owned"
