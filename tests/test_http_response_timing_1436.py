from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.http_response_timing import ResponseTimingMiddleware
def test_timing():
    app=FastAPI()
    app.add_middleware(ResponseTimingMiddleware)
    @app.get("/")
    def endpoint(): return {"ok":True}
    r=TestClient(app).get("/")
    assert r.status_code==200
    assert r.json()=={"ok":True}
    assert r.headers["server-timing"].startswith("app;dur=")
    assert float(r.headers["server-timing"].split("=")[1])>=0
    assert TestClient(app).get("/missing").status_code==404
