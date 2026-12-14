import hashlib,hmac,json
from pyweb import Database
from pyweb.paddle_payments import Payments,PaddlePayment
from pyweb.persistent_webhook_inbox import InboxEvent
def test_monotonic_transaction_events():
    db=Database("sqlite://")
    for model in (PaddlePayment,InboxEvent):model.__table__.create(db.engine)
    service=Payments(db,b"secret");c="ctm_"+"a"*26;t="txn_"+"b"*26
    def send(e,second,status):
        raw=json.dumps({"event_id":"evt_"+e*26,"event_type":"transaction.updated","occurred_at":f"2026-01-01T00:00:{second:02d}Z","data":{"id":t,"customer_id":c,"status":status,"currency_code":"USD","details":{"totals":{"total":"500"}}}}).encode()
        return service.handle(raw,"ts=100;h1="+hmac.new(b"secret",b"100:"+raw,hashlib.sha256).hexdigest(),now=100)
    try:
        assert send("a",2,"completed")
        assert not send("a",2,"completed")
        assert send("b",1,"paid")
        assert service.get(c,t)["status"]=="completed"
        assert service.get("ctm_"+"z"*26,t) is None
    finally:db.engine.dispose()
