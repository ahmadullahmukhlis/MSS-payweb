from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.monitoring_http_inflight_gauge import InFlight,InFlightMiddleware
def test_gauge():
    gauge=InFlight()
    app=FastAPI()
    app.add_middleware(InFlightMiddleware,gauge=gauge)
    @app.get("/")
    def index():return gauge.snapshot()
    assert TestClient(app).get("/").json()=={"active":1,"peak":1}
    assert gauge.snapshot()=={"active":0,"peak":1}
