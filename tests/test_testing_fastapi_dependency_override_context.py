import pytest
from fastapi import FastAPI,Depends
from fastapi.testclient import TestClient
from pyweb.testing_fastapi_dependency_override_context import dependency_overrides
def test_override():
    app=FastAPI()
    def source():return "original"
    @app.get("/")
    def home(value=Depends(source)):return value
    client=TestClient(app)
    with pytest.raises(RuntimeError):
        with dependency_overrides(app,{source:lambda:"fake"}):
            assert client.get("/").json()=="fake"
            raise RuntimeError()
    assert client.get("/").json()=="original"
