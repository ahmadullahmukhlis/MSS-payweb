from fastapi.testclient import TestClient
from pyweb.core import Application
from pyweb.security_response_hardening_provider import ResponseSecurityProvider

def test_headers():
    app=Application(providers=[ResponseSecurityProvider(hsts=True)])
    @app.get("/test")
    def route():return {"ok":True}
    client=TestClient(app)
    response=client.get("/test")
    assert response.headers["x-content-type-options"]=="nosniff"
    assert response.headers["strict-transport-security"]=="max-age=31536000"
    assert client.get("/missing").headers["x-frame-options"]=="DENY"
