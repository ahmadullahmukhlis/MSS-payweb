import pytest
from fastapi import FastAPI,Depends
from fastapi.testclient import TestClient
from pyweb.spark_entitlements import SaaSPlans
from pyweb.spark_route_guard import BillingContext,require_capabilities

class Plans(SaaSPlans):
    def __init__(self):self.granted={"read"};self.calls=[]
    def capabilities(self,p,c,s):
        self.calls.append((p,c,s));return frozenset(self.granted)
def test_require_all_capabilities():
    service=Plans();app=FastAPI()
    def context():return BillingContext(1,"cus_demo","sub_demo")
    @app.get("/reports",dependencies=[Depends(require_capabilities(service,context,"read","export"))])
    def report():return {"ok":True}
    with TestClient(app) as c:
        assert c.get("/reports").status_code==403
        service.granted.add("export")
        assert c.get("/reports").status_code==200
    assert service.calls==[(1,"cus_demo","sub_demo")]*2
    with pytest.raises(ValueError):require_capabilities(service,context)
