from types import SimpleNamespace
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import BaseModel
from pyweb.reverb_client_events import Event,client_event_router

class Message(BaseModel):
    text:str
    data:dict

PATH="/broadcast/client-events/room/message"

def client(policy,user=1,allow=lambda k:True,subject_for=str):
    calls=[]
    bus=SimpleNamespace(publish=lambda c,p:calls.append((c,p)))
    app=FastAPI()
    app.include_router(client_event_router(bus,lambda:user,{"message":Event(Message,policy)},
        SimpleNamespace(allow=allow),subject_for))
    return TestClient(app),calls

@pytest.mark.parametrize("raw",[
    b'{"text":"a","text":"b","data":{}}',
    b'{"text":"a","data":{"x":1,"x":2}}',
    b'{"text":"a","data":{"x":NaN}}',
    b'{"text":"a","data":{"x":1e999}}',
])
def test_invalid_json_never_reaches_policy(raw):
    c,calls=client(lambda *a:pytest.fail("policy invoked"))
    with c:
        r=c.post(PATH,content=raw,headers={"Content-Type":"application/json"})
        assert r.status_code==422
        assert r.headers["cache-control"]=="no-store"
    assert calls==[]

def test_policy_cannot_mutate_published_snapshot():
    def permit(user,channel,data):
        data.text="modified"
        data.data["nested"].append(2)
        return True
    c,calls=client(permit)
    with c:
        assert c.post(PATH,json={"text":"original","data":{"nested":[1]}}).status_code==204
    assert calls==[("room",{"event":"client-message","sender":"1","data":{"text":"original","data":{"nested":[1]}}})]

def test_missing_principal_not_resolved():
    c,calls=client(lambda *a:True,user=None,subject_for=lambda u:pytest.fail("resolved"))
    with c:
        assert c.post(PATH,json={"text":"a","data":{}}).status_code==403
    assert calls==[]

def test_duplicate_content_type_rejected():
    c,calls=client(lambda *a:True)
    with c:
        assert c.post(PATH,content=b'{}',headers=[("Content-Type","application/json"),("Content-Type","application/json")]).status_code==415
    assert calls==[]

def test_async_policy_rejected_without_publication():
    async def authorize(*args):return True
    c,calls=client(authorize)
    with c,pytest.raises(TypeError):
        c.post(PATH,json={"text":"a","data":{}})
    assert calls==[]
