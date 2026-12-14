from pyweb.database import Database
from pyweb.billing import Subscription
from pyweb.billing_subscription_freshness_gate import fresh_entitlement
def test_gate():
    db=Database("sqlite://")
    Subscription.__table__.create(db.engine)
    with db.transaction() as s:s.add(Subscription(id="sub_a",customer="cus_a",status="active",event_time=100))
    assert fresh_entitlement(db,"cus_a",now=110,max_age=20)
    assert not fresh_entitlement(db,"cus_a",now=121,max_age=20)
    assert not fresh_entitlement(db,"cus_b",now=110,max_age=20)
