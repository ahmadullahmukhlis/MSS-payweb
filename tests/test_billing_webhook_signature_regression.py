import pytest
from pyweb.database import Database
from pyweb.billing import BillingEvent,Subscription,StripeWebhooks
from pyweb.billing_webhook_signature_regression import signed_fixture
def test_replay():
    db=Database("sqlite://")
    for model in (BillingEvent,Subscription):model.__table__.create(db.engine)
    service=StripeWebhooks(db,"synthetic")
    body,signature=signed_fixture({"id":"evt_demo","type":"customer.subscription.created","created":100,"data":{"object":{"id":"sub_demo","customer":"cus_demo","status":"active"}}},"synthetic",100)
    with pytest.raises(ValueError):service.handle(body+b" ",signature,now=100)
    with pytest.raises(ValueError):service.handle(body,signature,now=401)
    assert service.handle(body,signature,now=100) is True
    assert service.handle(body,signature,now=100) is False
