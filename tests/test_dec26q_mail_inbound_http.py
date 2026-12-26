import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.database import Database
from pyweb.queue import Queue,Job
from pyweb.mail_inbound_queue import InboundMailQueue,InboundMailRecord
from pyweb.mail_inbound_http import SignedInboundMail,signed_mail_body
from pyweb.webhook_rotating_signature_keys import RotatingWebhookKeys,WebhookKey,rotation_signature_header
from sqlalchemy import select,func

RAW=b"From: sender@example.org\r\nTo: inbox@example.org\r\nSubject: Private\r\n\r\nHello\r\n"

@pytest.fixture
def service(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"mail.db"))
    Job.__table__.create(db.engine)
    InboundMailRecord.__table__.create(db.engine)
    q=Queue(db);q.register("mail.inbound",lambda p:None)
    keys=RotatingWebhookKeys({"k":WebhookKey(b"k"*32,0,10000)})
    api=SignedInboundMail(InboundMailQueue(q,"mail.inbound",max_bytes=1024),"provider",keys,
                         authorize=lambda actor,source,delivery:delivery!="denied",clock=lambda:1000)
    app=FastAPI();app.include_router(api.router())
    yield TestClient(app),keys,db
    db.dispose()

def post(c,keys,*,raw=RAW,delivery="one",signed_id=None,source="provider",signed_raw=None,stamp=1000,extra=None):
    signature=rotation_signature_header(keys,"k",signed_mail_body(source,signed_id or delivery,raw if signed_raw is None else signed_raw),stamp)
    headers={"Content-Type":"message/rfc822","X-Delivery-ID":delivery,"X-Webhook-Signature":signature}
    headers.update(extra or {})
    return c.post("/mail/inbound",content=raw,headers=headers)

def test_delivery(service):
    c,k,db=service
    response=post(c,k)
    assert response.status_code==202 and response.json()=={"accepted":True,"duplicate":False}
    assert response.headers["cache-control"]=="no-store"
    with db.transaction() as s:assert s.scalar(select(func.count()).select_from(Job))==1

def test_duplicate(service):
    c,k,db=service;post(c,k)
    assert post(c,k).json()["duplicate"]
    with db.transaction() as s:assert s.scalar(select(func.count()).select_from(Job))==1

def test_identity_binding(service):
    c,k,_=service
    assert post(c,k,delivery="two",signed_id="one").status_code==401

def test_source_binding(service):
    c,k,_=service
    assert post(c,k,source="other").status_code==401

def test_tampered_mime(service):
    c,k,_=service
    assert post(c,k,raw=RAW+b"changed",signed_raw=RAW).status_code==401

def test_stale(service):
    c,k,_=service
    assert post(c,k,stamp=1).status_code==401

def test_denied(service):
    c,k,_=service
    assert post(c,k,delivery="denied").status_code==403

def test_budget(service):
    c,k,_=service
    assert post(c,k,raw=RAW+b"x"*1024).status_code==413

def test_conflicting_delivery(service):
    c,k,_=service;post(c,k)
    assert post(c,k,raw=RAW+b"changed").status_code==400

def test_content_type(service):
    c,k,_=service
    assert post(c,k,extra={"Content-Type":"application/json"}).status_code==400
