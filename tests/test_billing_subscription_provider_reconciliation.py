import httpx,pytest
from types import SimpleNamespace
from pyweb.database import Database
from pyweb.billing import Subscription
from pyweb.billing_subscription_provider_reconciliation import SubscriptionReconciler
def test_reconcile():
    db=Database("sqlite://")
    Subscription.__table__.create(db.engine)
    with db.transaction() as s:s.add(Subscription(id="sub_123",customer="cus_123",status="active",event_time=1))
    calls=[]
    def mock(request):
        calls.append(request)
        return httpx.Response(200,json={"id":"sub_123","customer":"cus_123","status":"canceled"})
    with httpx.Client(transport=httpx.MockTransport(mock)) as client:
        service=SubscriptionReconciler(db,SimpleNamespace(client=client,secret="synthetic"))
        with pytest.raises(LookupError):service.inspect("sub_123","cus_other")
        assert not calls
        assert service.inspect("sub_123","cus_123")["matches"] is False
