from fastapi.testclient import TestClient
from pyweb.core import Application
from pyweb.distributed_service_readiness_provider import ReadinessProvider
def test_readiness():
    app=Application(providers=[ReadinessProvider({"cache":lambda:True,"database":lambda:False})])
    r=TestClient(app).get("/ready/dependencies")
    assert r.status_code==503 and r.json()=={"ready":False}
    assert r.headers["cache-control"]=="no-store"
