from pyweb import Database
from pyweb.spark_snapshots import CachedPlans,Snapshot
from pyweb.spark_entitlements import SaaSPlans
from pyweb.billing_advanced import StripeBilling
def test_first_invalidation_blocks_inflight_refresh():
    db=Database("sqlite://");Snapshot.__table__.create(db.engine)
    now=[100.0]
    billing=StripeBilling("test",lambda *a:True,success_url="https://example.test/ok",cancel_url="https://example.test/no")
    class Plans(SaaSPlans):
        def capabilities(self,*args):
            now[0]=101.0
            cache.invalidate(*args)
            return {"reports"}
    cache=CachedPlans(db,Plans(billing,{"price_pro":["reports"]}),clock=lambda:now[0])
    try:
        assert not cache.refresh(1,"cus_demo","sub_demo")
        with db.transaction() as s:
            row=s.get(Snapshot,("cus_demo","sub_demo"))
            assert row.observed==101000000 and row.expires==0
    finally:billing.close();db.engine.dispose()
