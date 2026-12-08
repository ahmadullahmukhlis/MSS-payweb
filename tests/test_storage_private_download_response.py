import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.filesystem import Storage
from pyweb.storage_private_download_response import private_download

def test_download(tmp_path):
    disk=Storage(tmp_path)
    disk.put("a",b"abc")
    with pytest.raises(PermissionError):private_download(disk,"a","guest",lambda *a:False)
    app=FastAPI()
    @app.get("/")
    def download():return private_download(disk,"a","admin",lambda *a:True)
    result=TestClient(app).get("/")
    assert result.content==b"abc"
    assert result.headers["cache-control"]=="private, no-store"
