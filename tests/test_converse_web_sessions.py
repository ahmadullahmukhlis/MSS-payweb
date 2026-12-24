import json
from contextlib import contextmanager
import pytest
from sqlalchemy import create_engine,select
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.queue import Queue,Job
from pyweb.converse_web_sessions import WebConversation,WebConversations,web_chat_router,ConversationConflict


class DB:
    def __init__(self):
        self.engine=create_engine("sqlite://",poolclass=StaticPool,connect_args={"check_same_thread":False})
        WebConversation.__table__.create(self.engine)
        Job.__table__.create(self.engine)
    @contextmanager
    def transaction(self):
        with Session(self.engine) as s,s.begin():yield s


def setup():
    db=DB()
    q=Queue(db)
    service=WebConversations(q,"chat.reply")
    q.register("chat.reply",service.reply_handler(lambda owner:owner,
        lambda user,rows:"Answer: "+rows[-1]["content"]))
    return db,q,service


def payload(db):
    with db.transaction() as s:
        return json.loads(s.scalars(select(Job).order_by(Job.id.desc())).first().payload)


def test_transactional_reply_and_replay():
    db,q,service=setup()
    identity=service.create("a")
    assert service.submit("a",identity,"hello",revision=0)==1
    assert service.get("a",identity).pending
    with pytest.raises(ConversationConflict):
        service.submit("a",identity,"again",revision=0)
    with pytest.raises(LookupError):
        service.get("b",identity)
    job=payload(db)
    assert q.handlers["chat.reply"](job)
    assert not q.handlers["chat.reply"](job)
    row=service.get("a",identity)
    assert row.revision==2 and not row.pending
    assert row.messages==({"role":"user","content":"hello"},{"role":"assistant","content":"Answer: hello"})


def test_cancel_rejects_old_worker():
    db,q,service=setup()
    identity=service.create("a")
    service.submit("a",identity,"hello",revision=0)
    job=payload(db)
    assert service.cancel("a",identity,revision=1)==2
    assert q.handlers["chat.reply"](job) is False
    assert service.get("a",identity).messages==()


def test_enqueue_failure_rolls_back(monkeypatch):
    db,q,service=setup()
    identity=service.create("a")
    def fail(*a,**k):raise RuntimeError("failed")
    monkeypatch.setattr(q,"dispatch",fail)
    with pytest.raises(RuntimeError):
        service.submit("a",identity,"hello",revision=0)
    assert service.get("a",identity).revision==0
    assert service.get("a",identity).messages==()


def test_web_transport():
    db,q,service=setup()
    app=FastAPI()
    app.include_router(web_chat_router(service,lambda:"a",lambda user:user,
        lambda user:True,lambda request,user:request.headers.get("x-approved")=="yes"))
    client=TestClient(app)
    assert client.post("/converse/web/sessions").status_code==403
    response=client.post("/converse/web/sessions",headers={"x-approved":"yes"})
    assert response.status_code==201
    url="/converse/web/sessions/"+response.json()["id"]
    assert client.post(url+"/messages",json={"text":"hi","revision":0},headers={"x-approved":"yes"}).status_code==202
    assert client.get(url).json()["pending"] is True
    assert client.get(url).headers["cache-control"]=="private, no-store"
    assert client.post(url+"/messages",json={"text":"hi","revision":0},headers={"x-approved":"yes"}).status_code==409
