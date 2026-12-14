import hashlib,hmac,json
import pytest
from pyweb import Database
from pyweb.paddle_subscriptions import PaddleSubscription,PaddleSubscriptions
from pyweb.persistent_webhook_inbox import InboxEvent

def test_ordering_replay_and_customer_scope():
    db=Database("sqlite://")
    for model in (PaddleSubscription,InboxEvent):model.__table__.create(db.engine)
    service=PaddleSubscriptions(db,b"secret")
    customer="ctm_"+"a"*26
    def send(eid,second,status,owner=customer):
        body=json.dumps({"event_id":"evt_"+eid*26,"event_type":"subscription.updated","occurred_at":f"2026-01-01T00:00:{second:02d}.000000Z","data":{"id":"sub_"+"b"*26,"customer_id":owner,"status":status}}).encode()
        sig="ts=100;h1="+hmac.new(b"secret",b"100:"+body,hashlib.sha256).hexdigest()
        return service.handle(body,sig,now=100)
    try:
        assert send("a",20,"active")
        assert not send("a",20,"active")
        assert send("b",10,"paused")
        assert service.page(customer)["data"][0]["status"]=="active"
        assert service.page("ctm_"+"z"*26)["data"]==[]
        with pytest.raises(ValueError):send("c",30,"paused","ctm_"+"z"*26)
        with pytest.raises(ValueError):send("d",20,"canceled")
        assert send("e",21,"canceled")
        assert service.page(customer)["data"][0]["status"]=="canceled"
    finally:db.engine.dispose()
