import hashlib,hmac,json,time
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.paddle_payments import Payments,PaddlePayment
from pyweb.persistent_webhook_inbox import InboxEvent
from pyweb.paddle_payment_routes import payment_router
def test_signed_endpoint_replay_and_size(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"paddle.db"))
    for model in (PaddlePayment,InboxEvent):model.__table__.create(db.engine)
    service=Payments(db,b"secret")
    app=FastAPI();app.include_router(payment_router(service))
    customer="ctm_"+"a"*26;txn="txn_"+"b"*26
    raw=json.dumps({"event_id":"evt_"+"c"*26,"event_type":"transaction.completed","occurred_at":"2026-01-01T00:00:00Z","data":{"id":txn,"customer_id":customer,"status":"completed","currency_code":"USD","details":{"totals":{"total":"500"}}}}).encode()
    stamp=str(int(time.time()))
    signature="ts="+stamp+";h1="+hmac.new(b"secret",stamp.encode()+b":"+raw,hashlib.sha256).hexdigest()
    try:
        with TestClient(app) as client:
            path="/billing/paddle/transaction-webhook"
            assert client.post(path,content=raw).status_code==400
            headers={"Paddle-Signature":signature}
            assert client.post(path,content=raw,headers=headers).json()["processed"]
            assert not client.post(path,content=raw,headers=headers).json()["processed"]
            assert client.post(path,content=raw+b" ",headers=headers).status_code==400
            assert client.post(path,content=b"x"*1048577,headers=headers).status_code==413
            assert service.get(customer,txn)["status"]=="completed"
    finally:db.engine.dispose()
