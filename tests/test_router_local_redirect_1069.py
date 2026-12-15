import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.core import Router

def test_static_local_redirect():
    router=Router().redirect("/old","/new?from=old",status_code=308)
    app=FastAPI();app.include_router(router)
    with TestClient(app) as client:
        response=client.get("/old",follow_redirects=False)
        assert response.status_code==308
        assert response.headers["location"]=="/new?from=old"
    for destination in ("https://example.test","//example.test","/%2fexample.test","/bad%0aheader","/bad\\path"):
        with pytest.raises(ValueError):Router().redirect("/old",destination)
    with pytest.raises(ValueError):Router().redirect("/old","/new",status_code=200)
