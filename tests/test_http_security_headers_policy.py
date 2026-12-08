from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.http_security_headers_policy import SecurityHeaders

def test_headers():
    app=FastAPI()
    app.add_middleware(SecurityHeaders,csp="default-src 'self'")
    @app.get("/")
    def home():return {}
    response=TestClient(app).get("/")
    assert response.headers["x-frame-options"]=="DENY"
    assert response.headers["content-security-policy"]=="default-src 'self'"
    assert "strict-transport-security" not in response.headers
