import asyncio
import pytest
from fastapi import FastAPI,Request,Depends,HTTPException
from fastapi.testclient import TestClient
from pyweb.http_json_body_strict import strict_json,strict_json_object,strict_json_dependency

@pytest.mark.parametrize("reader",[strict_json,strict_json_object])
def test_consistent_media_numbers_and_framing(reader):
    app=FastAPI()
    @app.post("/")
    async def endpoint(request:Request):
        return await reader(request,max_bytes=128)
    client=TestClient(app)
    headers={"Content-Type":"application/json"}
    assert client.post("/",json={"x":1}).json()=={"x":1}
    for raw in ('{"x":1e999}','{"x":NaN}','{"x":1,"x":2}'):
        assert client.post("/",content=raw,headers=headers).status_code==400
    for media in ("application/json; charset=latin1","text/plain"):
        assert client.post("/",content="{}",headers={"Content-Type":media}).status_code==415
    assert client.post("/",content="{}",headers={**headers,"Content-Encoding":"gzip"}).status_code==415
    assert client.post("/",content="{}",headers={**headers,"Content-Length":"1"}).status_code==400
    assert client.post("/",content="x"*129,headers=headers).status_code==413

def test_dependency_suffix_and_limits():
    app=FastAPI()
    dependency=strict_json_dependency(allow_suffix=True,required=["x"],allowed=["x"],max_messages=2)
    @app.post("/")
    async def endpoint(value=Depends(dependency)):return value
    client=TestClient(app)
    assert client.post("/",content='{"x":1}',headers={"Content-Type":"application/vnd.example+json"}).json()=={"x":1}
    assert client.post("/",json={"y":2}).status_code==422
    for options in ({"timeout":True},{"timeout":float("inf")},{"max_messages":0}):
        with pytest.raises(ValueError):strict_json_dependency(**options)

@pytest.mark.parametrize("mode,status",[("flood",413),("slow",408),("disconnect",400)])
def test_direct_asgi_intake(mode,status):
    async def run():
        async def receive():
            if mode=="slow":
                await asyncio.sleep(1)
            if mode=="disconnect":return {"type":"http.disconnect"}
            return {"type":"http.request","body":b"","more_body":True}
        req=Request({"type":"http","method":"POST","headers":[(b"content-type",b"application/json")]},receive)
        with pytest.raises(HTTPException) as err:
            await strict_json(req,max_messages=3,timeout=.01)
        assert err.value.status_code==status
        assert err.value.headers["Cache-Control"]=="no-store"
    asyncio.run(run())


def test_cached_request_body_remains_available():
    app=FastAPI()
    @app.post("/")
    async def endpoint(request:Request):
        await request.body()
        return await strict_json(request,max_bytes=128)
    assert TestClient(app).post("/",json={"x":1}).json()=={"x":1}
