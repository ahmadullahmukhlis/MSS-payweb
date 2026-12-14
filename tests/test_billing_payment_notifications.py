import json
import pytest
from sqlalchemy import select
from pyweb import Database
from pyweb.queue import Queue,Job
from pyweb.persistent_webhook_inbox import InboxEvent
from pyweb.billing_webhook_signature_regression import signed_fixture
from pyweb.billing_payment_notifications import PaymentNotifications,notification_handler

def test_signed_event_queues_once_without_secrets():
    db=Database("sqlite://")
    for model in (Job,InboxEvent):model.__table__.create(db.engine)
    queue=Queue(db)
    queue.register("payment-notify",lambda payload:None)
    service=PaymentNotifications(queue,b"secret","payment-notify")
    event={"id":"evt_demo","type":"invoice.payment_action_required","data":{"object":{"object":"invoice","id":"in_demo","customer":"cus_demo","payment_intent":"pi_demo","client_secret":"private"}}}
    body,signature=signed_fixture(event,"secret",100)
    try:
        assert service.handle(body,signature,now=100)
        assert not service.handle(body,signature,now=100)
        with pytest.raises(ValueError):service.handle(body+b" ",signature,now=100)
        with pytest.raises(ValueError):service.handle(body,signature,now=401)
        with db.transaction() as s:
            jobs=list(s.scalars(select(Job)))
            assert len(jobs)==1
            assert json.loads(jobs[0].payload)=={"event_id":"evt_demo","customer":"cus_demo","invoice":"in_demo","payment":"pi_demo"}
            assert "private" not in jobs[0].payload
    finally:db.engine.dispose()

def test_worker_rechecks_current_provider_state():
    sent=[]
    class Billing:
        state="requires_action"
        def _permit(self,*args):pass
        def _owned(self,path,identity,prefix,customer):
            return {"status":"open","payment_intent":"pi_demo"} if prefix=="in" else {"status":self.state}
    billing=Billing()
    handler=notification_handler(billing,lambda customer:1,lambda user,data:sent.append((user,data)))
    event={"event_id":"evt_demo","customer":"cus_demo","invoice":"in_demo","payment":"pi_demo"}
    handler(event)
    assert len(sent)==1 and sent[0][1]["payment"]=="pi_demo"
    billing.state="succeeded"
    handler(event)
    assert len(sent)==1
