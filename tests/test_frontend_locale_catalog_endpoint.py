from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.frontend_locale_catalog_endpoint import catalog_router
def test_catalog():
    app=FastAPI()
    app.include_router(catalog_router({"ps":{"hello":"سلام"},"en":{"hello":"Hello"}}))
    c=TestClient(app)
    assert c.get("/frontend/locales/ps").json()=={"hello":"سلام"}
    assert c.get("/frontend/locales/unknown").status_code==404
