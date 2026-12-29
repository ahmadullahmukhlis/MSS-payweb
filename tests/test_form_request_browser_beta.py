import asyncio
import pytest
from fastapi import Depends,FastAPI,HTTPException,Request
from fastapi.testclient import TestClient
from pyweb.form_request import FormRequest


def client(**options):
    form=FormRequest({"name":"required|string"},authorize=lambda *_:True,**options)
    app=FastAPI()
    @app.post("/")
    async def store(values=Depends(form.dependency(lambda:1))):return values
    return TestClient(app)


def test_browser_form_opt_in():
    assert client().post("/",data={"name":"A"}).status_code==415
    c=client(allow_form=True)
    assert c.post("/",data={"name":"Mukhlis"}).json()=={"name":"Mukhlis"}
    assert c.post("/",json={"name":"A"}).json()=={"name":"A"}


def test_duplicate_browser_field_rejected():
    response=client(allow_form=True).post("/",content="name=A&name=B",
        headers={"content-type":"application/x-www-form-urlencoded"})
    assert response.status_code==400
    assert response.headers["cache-control"]=="no-store"


@pytest.mark.parametrize("media,body",[
    ("application/json",b'{"name":"a"}'),
    ("application/x-www-form-urlencoded",b"name=a"),
])
def test_unsupported_encoding_and_charset(media,body):
    c=client(allow_form=True)
    assert c.post("/",content=body,headers={"content-type":media,
        "content-encoding":"gzip"}).status_code==415
    assert c.post("/",content=body,headers={
        "content-type":media+"; charset=latin-1"}).status_code==415


def test_form_limits():
    assert client(allow_form=True,max_bytes=4).post("/",data={"name":"A"}).status_code==413
    assert client(allow_form=True,max_fields=1).post("/",data={"name":"A","other":"B"}).status_code==400
    assert client(max_depth=1).post("/",json={"name":[["A"]]}).status_code==400


def test_form_preparation_preserves_explicit_conversion():
    form=FormRequest({"count":"required|integer"},authorize=lambda *_:True,
        allow_form=True,prepare=lambda data:{"count":int(data["count"])})
    app=FastAPI()
    @app.post("/")
    async def store(values=Depends(form.dependency(lambda:1))):return values
    assert TestClient(app).post("/",data={"count":"3"}).json()=={"count":3}


@pytest.mark.parametrize("media,body",[("application/json",b'{"name":"a"}'),
    ("application/x-www-form-urlencoded",b"name=a")])
def test_body_framing_rejected(media,body):
    async def receive():
        return {"type":"http.request","body":body,"more_body":False}
    request=Request({"type":"http","method":"POST","path":"/","headers":[
        (b"content-type",media.encode()),(b"content-length",b"1")]},receive)
    form=FormRequest({"name":"string"},authorize=lambda *_:True,allow_form=True)
    with pytest.raises(HTTPException) as exc:asyncio.run(form.read(request))
    assert exc.value.status_code==400


def test_body_message_budget():
    async def receive():
        return {"type":"http.request","body":b"","more_body":True}
    request=Request({"type":"http","method":"POST","path":"/","headers":[
        (b"content-type",b"application/json")]},receive)
    form=FormRequest({"name":"string"},authorize=lambda *_:True,max_messages=2)
    with pytest.raises(HTTPException) as exc:asyncio.run(form.read(request))
    assert exc.value.status_code==413


def test_authorization_before_browser_intake():
    form=FormRequest({"name":"string"},authorize=lambda *_:False,allow_form=True)
    app=FastAPI()
    @app.post("/")
    async def store(values=Depends(form.dependency(lambda:1))):return values
    response=TestClient(app).post("/",content="bad%",
        headers={"content-type":"application/x-www-form-urlencoded"})
    assert response.status_code==403
