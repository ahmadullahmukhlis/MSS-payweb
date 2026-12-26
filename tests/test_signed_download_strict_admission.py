from types import SimpleNamespace
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.storage_signed_download import TemporaryDownloads
from pyweb.storage_signed_download_api import signed_download_router
from pyweb.signed_urls import SignedURLs

def test_signed_download_strict_admission():
    calls=[]
    class Disk:
        def open_read(self,name):
            calls.append(name)
            raise AssertionError("Malformed issuance must not open storage")
    service=TemporaryDownloads(Disk(),SignedURLs(b"k"*32,scope="download"))
    app=FastAPI()
    app.include_router(signed_download_router(service,lambda:{"id":1},lambda u:"1",lambda *a:True))
    c=TestClient(app);p=service.path+"/issue";h={"Content-Type":"application/json"}
    for raw,status in [(b'{"object":"safe","object":"other"}',400),(b'{"object":"safe","ttl":1e999}',400),(b'[]',422),(b'{"object":"'+b'x'*132000+b'"}',413)]:
        result=c.post(p,content=raw,headers=h)
        assert result.status_code==status,result.text
        assert result.headers["cache-control"]=="private, no-store"
    assert c.post(p+"/batch",content=b'{"entries":[{"object":"safe","object":"other"}]}',headers=h).status_code==400
    assert c.post(p,content=b'{"object":"safe"}',headers={"Content-Type":"text/plain"}).status_code==415
    assert c.post(p,json={"object":"safe","ttl":True}).status_code==422
    assert calls==[]
