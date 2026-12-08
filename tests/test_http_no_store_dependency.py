from fastapi import FastAPI,Depends
from fastapi.testclient import TestClient
from pyweb.http_no_store_dependency import no_store

def test_policy():
    app=FastAPI()
    @app.get("/",dependencies=[Depends(no_store)])
    def endpoint():return {"ok":True}
    assert TestClient(app).get("/").headers["cache-control"]=="private, no-store"
