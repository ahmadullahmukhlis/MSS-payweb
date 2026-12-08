import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.http_trusted_host_guard import install_host_guard

def test_host():
    app=FastAPI()
    install_host_guard(app,["example.org"])
    @app.get("/")
    def home(): return {"ok":True}
    client=TestClient(app)
    assert client.get("/",headers={"host":"example.org"}).status_code==200
    assert client.get("/",headers={"host":"evil.org"}).status_code==400
    with pytest.raises(ValueError): install_host_guard(FastAPI(),["*"])
