import json
from contextlib import contextmanager
from sqlalchemy import create_engine,select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool
from fastapi import FastAPI
from fastapi.testclient import TestClient
import pytest
from pyweb.queue import Queue,Job
from pyweb.converse_web_sessions import WebConversation,WebConversations,ConversationConflict,web_chat_router

class DB:
    def __init__(self):
        self.engine=create_engine("sqlite://",poolclass=StaticPool,connect_args={"check_same_thread":False})
        WebConversation.__table__.create(self.engine)
        Job.__table__.create(self.engine)
    @contextmanager
    def transaction(self):
        with Session(self.engine) as s,s.begin():yield s

def setup():
    db=DB();q=Queue(db);service=WebConversations(q,"reply")
    q.register("reply",service.reply_handler(lambda owner:owner,lambda *args:"answer"))
    return db,q,service

def test_owner_scoped_keyset_metadata():
    db,q,service=setup()
    ids=sorted(service.create("a") for _ in range(3))
    service.create("b")
    service.submit("a",ids[0],"private content",revision=0)
    first=service.list("a",limit=2)
    assert [r["id"] for r in first["data"]]==ids[:2]
    assert first["data"][0]=={"id":ids[0],"revision":1,"pending":True}
    assert first["next_cursor"]==ids[1]
    last=service.list("a",limit=2,after=first["next_cursor"])
    assert [r["id"] for r in last["data"]]==ids[2:]
    assert last["next_cursor"] is None
    assert service.list("missing")["data"]==[]

def test_delete_revision_and_queued_reply():
    db,q,service=setup()
    identity=service.create("a")
    service.submit("a",identity,"hello",revision=0)
    with db.transaction() as s:payload=json.loads(s.scalar(select(Job.payload)))
    with pytest.raises(LookupError):service.delete("b",identity,revision=1)
    with pytest.raises(ConversationConflict):service.delete("a",identity,revision=0)
    assert service.delete("a",identity,revision=1)
    assert q.handlers["reply"](payload) is False
    with pytest.raises(LookupError):service.get("a",identity)

def test_routes_apply_mutation_policy():
    db,q,service=setup()
    identity=service.create("a")
    app=FastAPI()
    app.include_router(web_chat_router(service,lambda:"a",lambda u:u,lambda u:True,
        lambda request,user:request.headers.get("x-approved")=="yes"))
    c=TestClient(app)
    base="/converse/web/sessions"
    assert c.get(base).json()["data"][0]["id"]==identity
    assert c.get(base).headers["cache-control"]=="private, no-store"
    assert c.delete(base+"/"+identity+"?revision=0").status_code==403
    r=c.delete(base+"/"+identity+"?revision=0",headers={"x-approved":"yes"})
    assert r.status_code==204 and r.headers["cache-control"]=="private, no-store"
    assert c.get(base).json()["data"]==[]
