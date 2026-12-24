import asyncio
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.precognition import LiveForm

HEADERS={"Precognition":"true","Precognition-Validate-Only":"email","Content-Type":"application/json"}

def setup(**options):
    app=FastAPI()
    form=LiveForm({"email":"required|email"})
    app.include_router(form.router(lambda:"user",lambda *a:True,**options))
    return app

def test_json_media_and_length():
    client=TestClient(setup())
    raw=b'{"email":"a@example.org"}'
    assert client.post("/validate",content=raw,headers=HEADERS).status_code==204
    for media in ("application/json; charset=latin1","text/plain"):
        assert client.post("/validate",content=raw,headers={**HEADERS,"Content-Type":media}).status_code==415
    assert client.post("/validate",content=raw,headers={**HEADERS,"Content-Length":"1"}).status_code==400
    assert client.post("/validate",content=b'{"email":1e999}',headers=HEADERS).status_code==400
    assert client.post("/validate",content=raw,headers={**HEADERS,"Content-Encoding":"gzip"}).status_code==415

def asgi_status(app,receive):
    async def run():
        sent=[]
        async def send(message):sent.append(message)
        scope={"type":"http","asgi":{"version":"3.0"},"http_version":"1.1",
               "method":"POST","scheme":"http","path":"/validate","raw_path":b"/validate",
               "query_string":b"","root_path":"","server":("localhost",80),
               "client":("localhost",1234),"headers":[(k.lower().encode(),v.encode()) for k,v in HEADERS.items()]}
        await app(scope,receive,send)
        start=next(m for m in sent if m["type"]=="http.response.start")
        assert (b"cache-control",b"no-store") in start["headers"]
        return start["status"]
    return asyncio.run(run())

def test_empty_chunk_flood_is_bounded():
    async def receive():return {"type":"http.request","body":b"","more_body":True}
    assert asgi_status(setup(max_messages=3),receive)==413

def test_intake_deadline():
    async def receive():
        await asyncio.sleep(1)
        return {"type":"http.request","body":b"{}","more_body":False}
    assert asgi_status(setup(intake_timeout=.01),receive)==408

def test_disconnect_and_invalid_limits():
    async def receive():return {"type":"http.disconnect"}
    assert asgi_status(setup(),receive)==400
    for opts in ({"max_messages":0},{"intake_timeout":float("nan")},{"intake_timeout":True}):
        with pytest.raises(ValueError):setup(**opts)


def test_authorization_can_read_cached_body():
    from fastapi import Request
    app=FastAPI()
    async def authorize(user,request):
        await request.body()
        return True
    app.include_router(LiveForm({"email":"required|email"}).router(lambda:"user",authorize))
    assert TestClient(app).post("/validate",json={"email":"a@example.org"},headers=HEADERS).status_code==204
