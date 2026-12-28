import httpx
import pytest
from types import SimpleNamespace
from sqlalchemy import event
from pyweb.database import Database
from pyweb.billing import Subscription
from pyweb.billing_subscription_provider_reconciliation import SubscriptionReconciler,inspect_snapshot_batch

@pytest.fixture
def service(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"billing.db"))
    Subscription.__table__.create(db.engine)
    with db.transaction() as s:
        for identity,customer in [("sub_a","cus_a"),("sub_b","cus_a"),("sub_c","cus_b")]:
            s.add(Subscription(id=identity,customer=customer,status="active",event_time=1))
    calls=[]
    def mock(req):
        identity=req.url.path.rsplit("/",1)[1]
        calls.append(identity)
        return httpx.Response(200,json={"id":identity,"customer":"cus_a","status":"active" if identity=="sub_a" else "canceled"})
    with httpx.Client(transport=httpx.MockTransport(mock)) as provider:
        yield SubscriptionReconciler(db,SimpleNamespace(client=provider,secret="test")),calls
    db.engine.dispose()

def test_preflight_and_order(service):
    svc,calls=service
    seen=[]
    def observe(conn,cursor,statement,parameters,context,executemany):
        if (conn.dialect.name=="sqlite"
                and context.execution_options.get("_pyweb_internal_sqlite_begin") is True
                and statement.strip().upper() in ("BEGIN","BEGIN DEFERRED","BEGIN IMMEDIATE","BEGIN EXCLUSIVE")):
            return
        seen.append(statement)

    event.listen(svc.db.engine,"before_cursor_execute",observe)
    try:rows=inspect_snapshot_batch(svc,["sub_b","sub_a"],"cus_a",actor=1,authorize=lambda *a:True)
    finally:event.remove(svc.db.engine,"before_cursor_execute",observe)
    assert len(seen)==1 and seen[0].lstrip().upper().startswith("SELECT")
    assert calls==["sub_b","sub_a"]
    assert [r["matches"] for r in rows]==[False,True]

def test_foreign_owner_before_provider(service):
    svc,calls=service
    with pytest.raises(LookupError):
        inspect_snapshot_batch(svc,["sub_a","sub_c"],"cus_a",actor=1,authorize=lambda *a:True)
    assert calls==[]

def test_policy_denial_before_provider(service):
    svc,calls=service
    with pytest.raises(PermissionError):
        inspect_snapshot_batch(svc,["sub_a","sub_b"],"cus_a",actor=1,authorize=lambda a,c,i:i=="sub_a")
    assert calls==[]
