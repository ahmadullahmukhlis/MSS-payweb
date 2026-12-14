from types import SimpleNamespace
from fastapi import FastAPI,Header
from fastapi.testclient import TestClient
from pydantic import BaseModel
from pyweb.reverb_client_events import Event,client_event_router
class Typing(BaseModel):
    active:bool
def test_client_cannot_forge_sender_or_event():
    events=[];bus=SimpleNamespace(publish=lambda c,p:events.append((c,p)))
    def user(x_user:int=Header(0)):return x_user
    app=FastAPI();app.include_router(client_event_router(bus,user,{"typing":Event(Typing,lambda u,c,d:u==1 and c=="room")},SimpleNamespace(allow=lambda k:True),str))
    with TestClient(app) as c:
        path="/broadcast/client-events/room/typing";h={"X-User":"1"}
        assert c.post(path,headers=h,json={"active":True,"sender":"2"}).status_code==422
        assert c.post(path,json={"active":True}).status_code==403
        assert c.post(path,headers=h,json={"active":True}).status_code==204
    assert events==[("room",{"event":"client-typing","sender":"1","data":{"active":True}})]
