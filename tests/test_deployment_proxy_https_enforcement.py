from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.deployment_proxy_https_enforcement import RequireHTTPS
def test_https():
    app=FastAPI()
    app.add_middleware(RequireHTTPS,exempt_paths=["/health"])
    @app.get("/")
    @app.get("/health")
    def index():return {}
    assert TestClient(app).get("/").status_code==400
    assert TestClient(app).get("/health").status_code==200
    assert TestClient(app,base_url="https://testserver").get("/").status_code==200
