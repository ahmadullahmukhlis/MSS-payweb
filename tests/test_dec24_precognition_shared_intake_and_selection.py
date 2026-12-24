import asyncio
import pytest
from fastapi import FastAPI,Request,HTTPException
from fastapi.testclient import TestClient
from pyweb.precognition import LiveForm
from pyweb.http_json_body_strict import read_json_bytes

HEADERS={"Precognition":"true","Precognition-Validate-Only":"name"}

def test_selection_rejects_malformed_direct_calls():
    form=LiveForm({"name":"required|string"})
    for fields in ("name",[[]],["name","name"],None):
        assert not form.valid_selection(fields)
        with pytest.raises(ValueError):form.preview({"name":"valid"},fields)

def test_shared_cached_intake_and_headers():
    form=LiveForm({"name":"required|string"})
    app=FastAPI()
    async def user(request:Request):
        await read_json_bytes(request,max_bytes=100)
        return 1
    app.include_router(form.router(user,lambda *a:True,max_bytes=100,max_messages=1))
    with TestClient(app) as c:
        r=c.post("/validate",json={"name":"valid"},headers=HEADERS)
        assert r.status_code==204
        assert r.headers["Precognition-Success"]=="true"
        assert r.headers["Cache-Control"]=="no-store"

def test_cached_message_budget_preserved():
    form=LiveForm({"name":"required|string"})
    async def run():
        async def user():return 1
        endpoint=form.router(user,lambda *a:True,max_messages=1).routes[0].endpoint
        messages=iter([{"type":"http.request","body":b'{"name":',"more_body":True},
                       {"type":"http.request","body":b'"valid"}',"more_body":False}])
        async def receive():return next(messages)
        request=Request({"type":"http","method":"POST","headers":[
            (b"content-type",b"application/json"),(b"precognition",b"true"),
            (b"precognition-validate-only",b"name")]},receive)
        await read_json_bytes(request,max_messages=2)
        with pytest.raises(HTTPException) as exc:await endpoint(request,user=1)
        assert exc.value.status_code==413
        assert exc.value.headers["Precognition"]=="true"
    asyncio.run(run())
