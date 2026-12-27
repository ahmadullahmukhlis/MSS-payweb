import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.frontend_spa_fallback_route import spa_router

@pytest.mark.parametrize("path,status", [("dashboard",200),("team/settings",200),("a%20b",404),("main.js",404),("a//b",404),("x"*2049,404)])
def test_legacy_navigation_path(path,status):
    app=FastAPI()
    app.include_router(spa_router("<html>App</html>"))
    response=TestClient(app).get("/app/"+path)
    assert response.status_code==status
    if status==404:
        assert response.headers["cache-control"]=="no-store"
