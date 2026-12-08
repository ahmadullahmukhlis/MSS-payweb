from pyweb.deployment_health_probes import health_router
from fastapi import FastAPI
from fastapi.testclient import TestClient

def test_failed_db():
    app=FastAPI()
    app.include_router(health_router(None,{"cache":lambda:True}))
    client=TestClient(app)
    assert client.get("/health/live").status_code==200
    response=client.get("/health/ready")
    assert response.status_code==503
    assert response.json()["checks"]=={"database":"unavailable","cache":"ok"}
