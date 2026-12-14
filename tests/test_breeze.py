from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest
from pyweb.breeze import breeze_router

def test_browser_starter_assets():
    app=FastAPI()
    app.include_router(breeze_router(api_prefix="/api"))
    with TestClient(app) as c:
        page=c.get("/breeze/login")
        assert page.status_code==200 and 'data-api="/api"' in page.text
        assert "frame-ancestors 'none'" in page.headers["content-security-policy"]
        script=c.get("/breeze/session.js")
        assert script.status_code==200 and 'X-CSRF-Token' in script.text
        assert 'localStorage' not in script.text
    with pytest.raises(ValueError):breeze_router(api_prefix="//other.example")
