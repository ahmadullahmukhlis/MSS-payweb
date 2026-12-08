from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.filesystem import Storage
from pyweb.storage_stream_download_response import download_response
def test_download(tmp_path):
    disk=Storage(tmp_path)
    disk.put("a",b"abc")
    app=FastAPI()
    @app.get("/{name}")
    def read(name:str):return download_response(disk,name,actor=1,authorize=lambda a,n:n!="private",max_bytes=3)
    c=TestClient(app)
    assert c.get("/a").content==b"abc"
    assert c.get("/private").status_code==404
    disk.put("big",b"abcd")
    assert c.get("/big").status_code==413
