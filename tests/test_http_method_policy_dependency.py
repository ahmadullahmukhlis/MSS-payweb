from fastapi import FastAPI,Depends
from fastapi.testclient import TestClient
from pyweb.http_method_policy_dependency import require_methods

def test_methods():
    app=FastAPI()
    @app.api_route("/",methods=["GET","POST"])
    def endpoint(method=Depends(require_methods("GET"))):return {"method":method}
    c=TestClient(app)
    assert c.get("/").json()=={"method":"GET"}
    r=c.post("/")
    assert r.status_code==405 and r.headers["allow"]=="GET"
