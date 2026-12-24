import json
import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import select,func
from pyweb import Database
from pyweb.queue import Queue,Job
from pyweb.persistent_webhook_inbox import InboxEvent
from pyweb.converse import telegram_router

SECRET="a"*32
HEADERS={"X-Telegram-Bot-Api-Secret-Token":SECRET,"Content-Type":"application/json"}

def setup(tmp_path,**options):
    db=Database("sqlite:///"+str(tmp_path/"messages.db"))
    Job.__table__.create(db.engine)
    InboxEvent.__table__.create(db.engine)
    q=Queue(db)
    q.register("reply",lambda p:None)
    app=FastAPI()
    app.include_router(telegram_router(q,secret=SECRET,bot_name="demo",job_name="reply",
                    resolve_principal=lambda chat:{"id":1},**options))
    return db,q,TestClient(app)

def update():
    return {"update_id":1,"message":{"chat":{"id":1,"type":"private"},"from":{"id":1,"is_bot":False},"text":"hi"}}

def counts(db):
    with db.transaction() as s:
        return [s.scalar(select(func.count()).select_from(m)) for m in (Job,InboxEvent)]

def test_strict_intake(tmp_path):
    db,q,client=setup(tmp_path,max_bytes=512)
    path="/converse/telegram"
    assert client.post(path,content=b'{"update_id":1,"update_id":2}',headers=HEADERS).status_code==400
    assert client.post(path,content=b'{"x":1e999}',headers=HEADERS).status_code==400
    assert client.post(path,content=b"x"*513,headers=HEADERS).status_code==413
    assert client.post(path,json=update(),headers={**HEADERS,"Content-Encoding":"gzip"}).status_code==415
    assert client.post(path,json=update(),headers={**HEADERS,"Content-Type":"text/plain"}).status_code==415
    assert counts(db)==[0,0]
    payload=update()
    payload["message"]["from"]["id"]=True
    assert client.post(path,json=payload,headers=HEADERS).status_code==204
    assert counts(db)==[0,0]
    response=client.post(path,json=update(),headers=HEADERS)
    assert response.status_code==204 and response.headers["cache-control"]=="private, no-store"
    assert client.post(path,json=update(),headers=HEADERS).status_code==204
    payload=update()
    payload["message"]["text"]="changed"
    assert client.post(path,json=payload,headers=HEADERS).status_code==400
    assert counts(db)==[1,1]

def test_atomic_enqueue_failure(tmp_path,monkeypatch):
    db,q,client=setup(tmp_path)
    def fail(*a,**k):raise RuntimeError("failed")
    monkeypatch.setattr(q,"dispatch",fail)
    with pytest.raises(RuntimeError):
        client.post("/converse/telegram",json=update(),headers=HEADERS)
    assert counts(db)==[0,0]
