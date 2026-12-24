import hashlib
import hmac
import json
from contextlib import contextmanager
from types import SimpleNamespace
import pytest
from sqlalchemy import create_engine,select,func
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.queue import Queue,Job
from pyweb.persistent_webhook_inbox import InboxEvent
from pyweb.converse_github import github_router,github_reply_handler

SECRET=b"x"*32


class DB:
    def __init__(self):
        self.engine=create_engine("sqlite://",poolclass=StaticPool,connect_args={"check_same_thread":False})
        Job.__table__.create(self.engine)
        InboxEvent.__table__.create(self.engine)
    @contextmanager
    def transaction(self):
        with Session(self.engine) as s,s.begin():
            yield s


def payload():
    return {"action":"created","installation":{"id":1},"repository":{"id":2},
            "issue":{"number":3},"comment":{"id":4,"body":"/ask Hello","user":{"id":5,"type":"User"}},
            "sender":{"id":5,"type":"User"}}


def setup(resolve=lambda *a:"principal"):
    db=DB()
    q=Queue(db)
    q.register("github.reply",lambda p:None)
    app=FastAPI()
    app.include_router(github_router(q,secret=SECRET,installation_id=1,repository_id=2,
                                    job_name="github.reply",resolve_principal=resolve))
    return db,q,TestClient(app)


def post(client,p,secret=SECRET):
    raw=json.dumps(p).encode()
    return client.post("/converse/github",content=raw,headers={"content-type":"application/json",
        "x-github-event":"issue_comment","x-hub-signature-256":"sha256="+hmac.new(secret,raw,hashlib.sha256).hexdigest()})


def count(db,model):
    with db.transaction() as s:
        return s.scalar(select(func.count()).select_from(model))


def test_authenticated_replay_and_conflict():
    db,q,client=setup()
    assert post(client,payload(),b"bad").status_code==403
    assert post(client,payload()).status_code==204
    assert post(client,payload()).status_code==204
    changed=payload()
    changed["comment"]["body"]="/ask changed"
    assert post(client,changed).status_code==400
    assert count(db,Job)==count(db,InboxEvent)==1


def test_scope_and_bot_filters():
    db,q,client=setup()
    p=payload()
    p["repository"]["id"]=9
    assert post(client,p).status_code==403
    p=payload()
    p["sender"]["type"]="Bot"
    assert post(client,p).status_code==204
    p=payload()
    p["issue"]["pull_request"]={}
    assert post(client,p).status_code==204
    assert count(db,Job)==0
    db,q,client=setup(lambda *a:None)
    assert post(client,payload()).status_code==204
    assert count(db,Job)==0


def test_enqueue_failure_rolls_back(monkeypatch):
    db,q,client=setup()
    def fail(*a,**kw):
        raise RuntimeError("failed")
    monkeypatch.setattr(q,"dispatch",fail)
    with pytest.raises(RuntimeError):
        post(client,payload())
    assert count(db,InboxEvent)==0


def test_reply_policy():
    calls=[]
    registry=SimpleNamespace(run=lambda actor,text:"reply:"+text)
    handler=github_reply_handler(registry,lambda *a:"local",lambda *a:calls.append(a),
                                installation_id=1,repository_id=2)
    job={"installation_id":1,"repository_id":2,"issue_number":3,"comment_id":4,"user_id":5,"text":"hi"}
    handler(job)
    assert calls==[(2,3,"reply:hi",4)]
    with pytest.raises(ValueError):
        handler({**job,"repository_id":9})
