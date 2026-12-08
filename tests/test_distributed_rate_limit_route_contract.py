from fastapi import FastAPI,Depends
from fastapi.testclient import TestClient
from pyweb.distributed_rate_limit_route_contract import limit_dependency
def test_limit():
    class Limiter:
        def __init__(self):self.seen=set()
        def allow(self,key):
            if key in self.seen:return False
            self.seen.add(key)
            return True
    app=FastAPI()
    @app.post("/",dependencies=[Depends(limit_dependency(Limiter(),lambda request:"test",namespace="write"))])
    def save():return {}
    c=TestClient(app)
    assert c.post("/").status_code==200
    assert c.post("/").status_code==429
