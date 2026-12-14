from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.spark_entitlements import SaaSPlans
from pyweb.spark_route_guard import BillingContext
from pyweb.spark_capabilities_api import capabilities_router
class Plans(SaaSPlans):
    def __init__(self):self.calls=[]
    def capabilities(self,p,c,s):
        self.calls.append((p,c,s));return frozenset({"reports","internal"})
def test_capabilities_never_expose_unlisted_flags_or_use_query_identity():
    plans=Plans();app=FastAPI();context=[None]
    def current():return context[0]
    app.include_router(capabilities_router(plans,current,exposed=["reports","export"]))
    with TestClient(app) as c:
        assert c.get("/billing/capabilities").status_code==401
        context[0]=BillingContext(1,"cus_demo","sub_demo")
        r=c.get("/billing/capabilities?customer=cus_other")
        assert r.json()=={"capabilities":{"export":False,"reports":True}}
        assert r.headers["cache-control"]=="private, no-store"
        assert plans.calls==[(1,"cus_demo","sub_demo")]
