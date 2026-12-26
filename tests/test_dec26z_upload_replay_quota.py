import hashlib
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.storage_resumable_upload import ResumableUploads
from pyweb.storage_resumable_http import ResumableUploadAPI
from pyweb.filesystem import Storage

def digest(b):return hashlib.sha256(b).hexdigest()
@pytest.fixture
def manager():
    m=ResumableUploads(max_total=20,max_sessions=4,max_owner_sessions=2,max_owner_bytes=10,max_chunk=4)
    try:yield m
    finally:m.close()
def start(m,owner="a",raw=b"abcd"):return m.start(owner,len(raw),digest(raw))
def test_quota_sessions(manager):
    start(manager);start(manager)
    with pytest.raises(OverflowError):start(manager)
    assert start(manager,"b")
def test_quota_bytes(manager):
    start(manager,raw=b"abcdefgh")
    with pytest.raises(OverflowError):start(manager)
    assert manager.owner_capacity("a")=={"sessions_remaining":1,"bytes_remaining":2}
def test_quota_released(manager):
    i=start(manager);manager.abort("a",i)
    assert manager.owner_capacity("a")=={"sessions_remaining":2,"bytes_remaining":10}
def test_replay(manager,tmp_path):
    i=start(manager);d=digest(b"abcd")
    assert manager.append_replay("a",i,0,b"abcd",sha256=d)=={"offset":4,"replayed":False}
    assert manager.append_replay("a",i,0,b"abcd",sha256=d)=={"offset":4,"replayed":True}
    disk=Storage(tmp_path);manager.complete("a",i,disk,"file")
    assert disk.get("file")==b"abcd"
def test_mismatch(manager):
    i=start(manager);manager.append("a",i,0,b"ab")
    with pytest.raises(ValueError):manager.append_replay("a",i,0,b"xx",sha256=digest(b"xx"))
    with pytest.raises(ValueError):manager.append_replay("a",i,1,b"bc",sha256=digest(b"bc"))
    assert manager.progress("a",i)["remaining"]==2
def test_owner_isolation(manager):
    i=start(manager)
    with pytest.raises(LookupError):manager.append_replay("b",i,0,b"abcd",sha256=digest(b"abcd"))
def test_clock_reversal():
    now=[10];m=ResumableUploads(clock=lambda:now[0])
    try:
        i=start(m);now[0]=9
        with pytest.raises(ValueError):m.status("a",i)
    finally:m.close()
def test_expiry_quota():
    now=[0];m=ResumableUploads(clock=lambda:now[0],max_owner_sessions=1)
    try:
        m.start("a",4,digest(b"abcd"),ttl=1);now[0]=2
        assert m.owner_capacity("a")["sessions_remaining"]==1
    finally:m.close()
def test_replay_http(manager,tmp_path):
    app=FastAPI();api=ResumableUploadAPI(manager,Storage(tmp_path),owner=lambda a:a,authorize=lambda *a:True,replay_chunks=True)
    app.include_router(api.router(lambda:"a"))
    c=TestClient(app);p={"key":"file"}
    i=c.post("/uploads",params=p,json={"size":4,"sha256":digest(b"abcd")}).json()["id"]
    headers={"Content-Type":"application/octet-stream","Upload-Offset":"0","X-Content-SHA256":digest(b"abcd")}
    assert c.patch("/uploads/"+i,params=p,content=b"abcd",headers=headers).json()=={"offset":4,"replayed":False}
    assert c.patch("/uploads/"+i,params=p,content=b"abcd",headers=headers).json()=={"offset":4,"replayed":True}
def test_bad_quota():
    with pytest.raises(ValueError):ResumableUploads(max_sessions=1,max_owner_sessions=2)
