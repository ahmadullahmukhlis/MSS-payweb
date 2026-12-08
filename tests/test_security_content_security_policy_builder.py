import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.security_content_security_policy_builder import ContentSecurityPolicy
def test_csp():
    app=FastAPI()
    app.add_middleware(ContentSecurityPolicy,directives={"default-src":["'none'"],"frame-ancestors":["'none'"]})
    assert TestClient(app).get("/missing").headers["content-security-policy"]=="default-src 'none'; frame-ancestors 'none'"
    with pytest.raises(ValueError):ContentSecurityPolicy(app,directives={"default-src":["x;script-src"]})
