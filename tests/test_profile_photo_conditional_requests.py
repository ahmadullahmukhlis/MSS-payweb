from io import BytesIO
from types import SimpleNamespace
import pytest
from fastapi import FastAPI,Header
from fastapi.testclient import TestClient
from pyweb.database import Database
from pyweb.auth import User
from pyweb.profile_photos import ProfilePhoto,install_profile_photos,MAX_UPLOAD
Image=pytest.importorskip("PIL.Image")
P="/api/account/photo"

def sample(color="blue",fmt="PNG"):
    output=BytesIO()
    Image.new("RGB",(30,20),color).save(output,format=fmt)
    return output.getvalue()

@pytest.fixture
def client():
    db=Database("sqlite:///:memory:")
    User.__table__.metadata.create_all(db.engine,tables=[User.__table__,ProfilePhoto.__table__])
    with db.transaction() as s:
        s.add_all([User(id=i,email=f"{i}@example.test",password_hash="unused") for i in (1,2)])
    def current(x_user:int=Header(1)):return {"id":x_user}
    app=FastAPI()
    install_profile_photos(app,SimpleNamespace(db=db,current_user=current))
    with TestClient(app) as c:yield c
    db.dispose()

def upload(client,content=None,**headers):
    return client.put(P,content=sample() if content is None else content,headers={"Content-Type":"image/png",**headers})

def test_conditional_reads_and_metadata(client):
    response=upload(client)
    assert response.status_code==200
    tag=response.headers["etag"]
    assert client.get(P+"/status").headers["etag"]==tag
    head=client.head(P)
    assert head.status_code==200 and head.content==b""
    assert int(head.headers["content-length"])==len(client.get(P).content)
    assert client.get(P,headers={"If-None-Match":tag}).status_code==304
    assert client.get(P,headers={"If-None-Match":"W/"+tag}).status_code==304
    assert client.get(P,headers={"X-User":"2","If-None-Match":tag}).status_code==404
    assert client.get(P,headers={"If-Match":'"'+"0"*64+'"'}).status_code==412

def test_atomic_replace_and_delete(client):
    first=upload(client,**{"If-None-Match":"*"})
    old=first.headers["etag"]
    assert upload(client,**{"If-None-Match":"*"}).status_code==412
    same=upload(client,**{"If-Match":old})
    assert same.json()["updated_at"]==first.json()["updated_at"]
    assert same.headers["etag"]==old
    changed=upload(client,sample("red"),**{"If-Match":old})
    assert changed.status_code==200
    assert changed.headers["etag"]!=old
    assert upload(client,sample("green"),**{"If-Match":old}).status_code==412
    assert client.delete(P,headers={"If-Match":old}).status_code==412
    assert client.delete(P,headers={"If-Match":changed.headers["etag"]}).status_code==204
    assert client.get(P).status_code==404

def test_media_and_header_validation(client):
    assert upload(client,sample(fmt="JPEG")).status_code==422
    assert upload(client,**{"Content-Length":str(MAX_UPLOAD+1)}).status_code==413
    assert upload(client,**{"If-Match":"invalid"}).status_code==400
    assert client.put(P,content=sample(),headers=[("Content-Type","image/png"),("Content-Type","image/jpeg")]).status_code==415
