from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb import horizon_redis_controls as controls

def test_confirmation_preflight(monkeypatch):
    calls=[]
    monkeypatch.setattr(controls,"_registry",lambda queues:queues)
    app=FastAPI()
    app.include_router(controls.redis_controls_router({"jobs":object()},lambda:"owner",lambda *args:calls.append(args) or True))
    response=TestClient(app).post("/horizon/redis/jobs/recover",json={"confirmed":False})
    assert response.status_code==403
    assert "no-store" in response.headers["cache-control"]
    assert not calls
