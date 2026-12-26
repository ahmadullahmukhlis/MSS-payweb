import hashlib
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.storage_resumable_upload import ResumableUploads
from pyweb.storage_resumable_http import ResumableUploadAPI
from pyweb.filesystem import Storage

D=hashlib.sha256(b"abcd").hexdigest()
@pytest.fixture
def service(tmp_path):
    m=ResumableUploads(max_total=20,max_sessions=5,max_owner_sessions=2,max_owner_bytes=8,max_chunk=4)
    actor=["a"]
    app=FastAPI()
    app.include_router(ResumableUploadAPI(m,Storage(tmp_path),owner=lambda a:a,authorize=lambda a,op,k:k!="denied").router(lambda:actor[0]))
    try:
        with TestClient(app) as c:yield m,c,actor
    finally:m.close()

def start(c,key,size=4):return c.post("/uploads",params={"key":key},json={"size":size,"sha256":D})

def test_cross_destination_sessions(service):
    m,c,a=service
    assert start(c,"a").status_code==201
    assert start(c,"b",0).status_code==201
    assert start(c,"c",0).status_code==413

def test_cross_destination_bytes(service):
    m,c,a=service
    assert start(c,"a",8).status_code==201
    assert start(c,"b",1).status_code==413

def test_principal_isolation(service):
    m,c,a=service
    assert start(c,"a",8).status_code==201
    a[0]="b"
    assert start(c,"b",8).status_code==201

def test_abort_releases_quota(service):
    m,c,a=service
    i=start(c,"a",8).json()["id"]
    assert c.delete("/uploads/"+i,params={"key":"a"}).status_code==200
    assert start(c,"b",8).status_code==201

def test_scope_separate_from_quota(service):
    m,c,a=service
    i=start(c,"a").json()["id"]
    assert c.get("/uploads/"+i,params={"key":"b"}).status_code==404

def test_capacity(service):
    m,c,a=service
    start(c,"a")
    r=c.get("/uploads/capacity",params={"key":"b"})
    assert r.json()=={"sessions":1,"reserved_bytes":4,"uploaded_bytes":0,"completed_sessions":0,"sessions_remaining":1,"bytes_remaining":4}
    assert r.headers["cache-control"]=="private, no-store"

def test_inventory_scope(service):
    m,c,a=service
    i=start(c,"a").json()["id"];start(c,"b")
    rows=c.get("/uploads/sessions",params={"key":"a"}).json()["items"]
    assert len(rows)==1 and rows[0]["id"]==i
    assert c.get("/uploads/sessions",params={"key":"denied"}).status_code==403

def test_progress(service):
    m,c,a=service
    i=start(c,"a").json()["id"]
    c.patch("/uploads/"+i,params={"key":"a"},content=b"abcd",headers={"Content-Type":"application/octet-stream","Upload-Offset":"0","X-Content-SHA256":D})
    assert c.get("/uploads/"+i+"/progress",params={"key":"a"}).json()=={"size":4,"offset":4,"remaining":0,"complete":True}
    assert c.get("/uploads/capacity",params={"key":"a"}).json()["uploaded_bytes"]==4

def test_trusted_quota_identity(service):
    m,c,a=service
    i=m.start("scope",4,D,quota_owner="principal")
    assert m.owner_capacity("principal")["bytes_remaining"]==4
    assert m.active_for("scope")== (i,)
    assert not m.active_for("principal")

def test_invalid_quota(service):
    m,c,a=service
    with pytest.raises(ValueError):m.start("scope",4,D,quota_owner="")
    assert m.capacity()["sessions_remaining"]==5
