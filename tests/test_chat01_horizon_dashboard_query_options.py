from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.horizon_dashboard import dashboard_router
def test_anonymous():
    app=FastAPI();app.include_router(dashboard_router(None,lambda:None,lambda *a:True))
    assert TestClient(app).get("/horizon/metrics").status_code==403
def test_invalid_window():
    app=FastAPI();app.include_router(dashboard_router(None,lambda:"actor",lambda *a:True))
    assert TestClient(app).get("/horizon?minutes=0").status_code==422
