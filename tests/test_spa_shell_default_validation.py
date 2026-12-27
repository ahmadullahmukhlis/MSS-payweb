import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.frontend_spa_fallback_route import spa_router

@pytest.mark.parametrize("prefix", ["/a//b", "/a/../b", "/a b", "/a?b"])
def test_invalid_prefix(prefix):
    with pytest.raises(ValueError):
        spa_router("<html>App</html>", prefix=prefix)

def test_blank_shell_rejected():
    with pytest.raises(ValueError):
        spa_router("   ")

def test_legacy_navigation_shell_headers():
    app = FastAPI()
    app.include_router(spa_router("<html>App</html>"))
    response = TestClient(app).get("/app/dashboard")
    assert response.status_code == 200
    assert response.headers["cache-control"] == "no-cache"
    assert response.headers["x-content-type-options"] == "nosniff"
