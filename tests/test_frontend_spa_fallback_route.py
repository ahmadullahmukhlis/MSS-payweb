from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.frontend_spa_fallback_route import spa_router
def test_spa():
    app=FastAPI()
    app.include_router(spa_router("<div id='app'></div>"))
    c=TestClient(app)
    assert c.get("/app/settings").status_code==200
    assert c.get("/app/missing.js").status_code==404
    assert c.get("/api/missing").status_code==404
