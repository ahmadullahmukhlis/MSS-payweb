import httpx
from pyweb import Database
from pyweb.billing_advanced import StripeBilling
from pyweb.spark_entitlements import SaaSPlans
from pyweb.spark_snapshots import CachedPlans,Snapshot

def test_corrupt_snapshot_never_grants_access():
    db=Database("sqlite://")
    Snapshot.__table__.create(db.engine)
    try:
        with httpx.Client(transport=httpx.MockTransport(lambda r:httpx.Response(500))) as client:
            billing=StripeBilling("test",lambda *a:True,success_url="https://example.test/ok",cancel_url="https://example.test/no",client=client)
            cache=CachedPlans(db,SaaSPlans(billing,{"price_pro":["reports"]}),clock=lambda:100.)
            for raw in ('{"reports":true}','"reports"','[{"reports":true}]','[','null'):
                with db.transaction() as s:
                    s.merge(Snapshot(customer="cus_demo",subscription="sub_demo",capabilities=raw,observed=1,expires=200000000))
                assert not cache.capabilities(1,"cus_demo","sub_demo")
            with db.transaction() as s:
                s.get(Snapshot,("cus_demo","sub_demo")).capabilities='["reports"]'
            assert cache.capabilities(1,"cus_demo","sub_demo")=={"reports"}
    finally:db.engine.dispose()
