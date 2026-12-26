import hashlib
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.filesystem import Storage
from pyweb.storage_resumable_upload import ResumableUploads
from pyweb.storage_resumable_http import ResumableUploadAPI

def digest(raw):return hashlib.sha256(raw).hexdigest()

@pytest.fixture
def service(tmp_path):
    m=ResumableUploads(max_total=100,max_chunk=3)
    disk=Storage(tmp_path)
    actor=["a"]
    app=FastAPI()
    api=ResumableUploadAPI(m,disk,owner=lambda a:a,authorize=lambda a,op,k:k!="denied",max_size=10)
    app.include_router(api.router(lambda:actor[0]))
    yield TestClient(app),disk,actor
    m.close()

def start(c,key="file",raw=b"abc"):
    response=c.post("/uploads",params={"key":key},json={"size":len(raw),"sha256":digest(raw)})
    assert response.status_code==201
    return response.json()["id"]

def append(c,i,raw=b"abc",offset=0,key="file",expected=None):
    return c.patch("/uploads/"+i,params={"key":key},content=raw,headers={
        "Content-Type":"application/octet-stream","Upload-Offset":str(offset),"X-Content-SHA256":expected or digest(raw)})

def test_complete(service):
    c,d,_=service;i=start(c)
    assert append(c,i).json()=={"offset":3}
    assert c.post("/uploads/"+i+"/complete",params={"key":"file"}).status_code==201
    assert d.get("file")==b"abc"

def test_owner_isolation(service):
    c,_,actor=service;i=start(c);actor[0]="b"
    assert c.get("/uploads/"+i,params={"key":"file"}).status_code==404

def test_destination_binding(service):
    c,_,_=service;i=start(c)
    assert append(c,i,key="other").status_code==404

def test_digest(service):
    c,_,_=service;i=start(c)
    assert append(c,i,expected=digest(b"bad")).status_code==409

def test_offset(service):
    c,_,_=service;i=start(c)
    assert append(c,i,offset=1).status_code==409

def test_size(service):
    c,_,_=service
    assert c.post("/uploads",params={"key":"file"},json={"size":11,"sha256":digest(b"")}).status_code==413

def test_chunk_budget(service):
    c,_,_=service;i=start(c,raw=b"abcd")
    assert append(c,i,raw=b"abcd").status_code==413

def test_denied(service):
    c,_,_=service
    assert c.post("/uploads",params={"key":"denied"},json={"size":3,"sha256":digest(b"abc")}).status_code==403

def test_no_overwrite(service):
    c,d,_=service;d.put("file",b"old");i=start(c);append(c,i)
    assert c.post("/uploads/"+i+"/complete",params={"key":"file"}).status_code==409
    assert d.get("file")==b"old"

def test_abort_and_private_status(service):
    c,_,_=service;i=start(c)
    assert c.get("/uploads/"+i,params={"key":"file"}).headers["cache-control"]=="private, no-store"
    assert c.delete("/uploads/"+i,params={"key":"file"}).status_code==200
    assert c.get("/uploads/"+i,params={"key":"file"}).status_code==404
