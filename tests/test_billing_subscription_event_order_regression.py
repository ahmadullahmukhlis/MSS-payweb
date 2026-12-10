import json,hmac,hashlib
from pyweb.database import Database
from pyweb.billing import BillingEvent,Subscription,StripeWebhooks
from pyweb.billing_subscription_event_order_regression import subscription_event
def test_out_of_order():
    db=Database("sqlite://")
    for model in (BillingEvent,Subscription):model.__table__.create(db.engine)
    service=StripeWebhooks(db,"synthetic")
    for event_id,created,status in [("evt_new",200,"canceled"),("evt_old",100,"active"),("evt_equal",200,"active")]:
        event=subscription_event("sub_1","cus_1",status,event_id=event_id,created=created)
        body=json.dumps(event).encode()
        signature="t=200,v1="+hmac.new(b"synthetic",b"200."+body,hashlib.sha256).hexdigest()
        assert service.handle(body,signature,now=200)
    with db.transaction() as s:
        assert s.get(Subscription,"sub_1").status=="canceled"
        assert s.get(Subscription,"sub_1").event_time==200
