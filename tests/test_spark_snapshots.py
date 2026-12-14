import httpx,pytest
from pyweb import Database
from pyweb.billing_advanced import StripeBilling
from pyweb.spark_entitlements import SaaSPlans
from pyweb.spark_snapshots import CachedPlans,Snapshot
def test_snapshot_expiry_and_revocation():
    db=Database("sqlite://");Snapshot.__table__.create(db.engine);clock=[100.]
    row={"id":"sub_demo","customer":"cus_demo","status":"active","items":{"has_more":False,"data":[{"price":{"id":"price_pro"},"quantity":1}]}}
    try:
        with httpx.Client(transport=httpx.MockTransport(lambda req:httpx.Response(200,json=row))) as client:
            billing=StripeBilling("test",lambda u,c,a:u==1,success_url="https://example.test/ok",cancel_url="https://example.test/no",client=client)
            cache=CachedPlans(db,SaaSPlans(billing,{"price_pro":["reports"]}),ttl=10,clock=lambda:clock[0])
            assert cache.capabilities(1,"cus_demo","sub_demo")==frozenset()
            assert cache.refresh(1,"cus_demo","sub_demo")=={"reports"}
            with pytest.raises(PermissionError):cache.capabilities(2,"cus_demo","sub_demo")
            clock[0]=111.;assert not cache.capabilities(1,"cus_demo","sub_demo")
            cache.refresh(1,"cus_demo","sub_demo");cache.invalidate(1,"cus_demo","sub_demo")
            assert not cache.capabilities(1,"cus_demo","sub_demo")
    finally:db.engine.dispose()
