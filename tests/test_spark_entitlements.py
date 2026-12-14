import httpx,pytest
from pyweb.billing_advanced import StripeBilling,BillingError
from pyweb.spark_entitlements import SaaSPlans

def test_entitlements_only_from_authorized_active_subscription():
    state={"id":"sub_1","customer":"cus_1","status":"active","items":{"has_more":False,"data":[{"price":{"id":"price_pro"},"quantity":1}]}}
    with httpx.Client(transport=httpx.MockTransport(lambda req:httpx.Response(200,json=state))) as client:
        billing=StripeBilling("test",lambda p,c,a:p==1 and c=="cus_1",success_url="https://example.org/ok",cancel_url="https://example.org/no",client=client)
        plans=SaaSPlans(billing,{"price_pro":["reports"]})
        assert plans.allows(1,"cus_1","sub_1","reports")
        assert not plans.allows(1,"cus_1","sub_1","admin")
        with pytest.raises(PermissionError):plans.allows(2,"cus_1","sub_1","reports")
        state["status"]="past_due"
        assert not plans.allows(1,"cus_1","sub_1","reports")
        state["status"]="active";state["items"]["has_more"]=True
        with pytest.raises(BillingError):plans.capabilities(1,"cus_1","sub_1")
