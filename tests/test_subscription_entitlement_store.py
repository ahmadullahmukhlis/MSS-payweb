from pyweb.database import Database
from pyweb.subscription_entitlement_store import Entitlement,Entitlements

def test_grants():
    db=Database("sqlite://")
    Entitlement.__table__.create(db.engine)
    now=[10]
    service=Entitlements(db,clock=lambda:now[0])
    service.grant("a","export","sub1",expires_at=20)
    service.grant("a","export","sub2")
    assert service.allows("a","export")
    assert not service.allows("b","export")
    assert service.revoke("a","export","sub2")
    now[0]=20
    assert not service.allows("a","export")
