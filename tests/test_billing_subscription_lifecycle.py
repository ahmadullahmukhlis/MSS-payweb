import time
from urllib.parse import parse_qs
import httpx,pytest
from pyweb.billing_subscription_lifecycle import SubscriptionLifecycle

def test_schedule_resume_and_immediate_cancel():
    state={"id":"sub_demo","customer":"cus_demo","status":"active","cancel_at_period_end":False,"current_period_end":int(time.time())+3600}
    calls=[]
    def handler(req):
        calls.append(req)
        if req.method=="POST":
            assert req.headers["idempotency-key"]
            state["cancel_at_period_end"]=parse_qs(req.content.decode())["cancel_at_period_end"]==["true"]
        if req.method=="DELETE":
            assert req.url.params["invoice_now"]=="true" and req.url.params["prorate"]=="true"
            state["status"]="canceled"
        return httpx.Response(200,json=state)
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        b=SubscriptionLifecycle("test",lambda p,c,a:p==1,success_url="https://example.org/ok",cancel_url="https://example.org/no",client=client)
        assert b.cancel(1,"cus_demo","sub_demo",request_id="cancel")["cancel_at_period_end"]
        assert not b.resume(1,"cus_demo","sub_demo",request_id="resume")["cancel_at_period_end"]
        assert b.cancel_now(1,"cus_demo","sub_demo",invoice_now=True,prorate=True)["status"]=="canceled"
        assert b.cancel_now(1,"cus_demo","sub_demo")["status"]=="canceled"
        assert len([req for req in calls if req.method=="DELETE"])==1
        with pytest.raises(ValueError):b.resume(1,"cus_demo","sub_demo",request_id="late")

def test_invoice_cancellation_requires_distinct_permission():
    with httpx.Client(transport=httpx.MockTransport(lambda req:pytest.fail("No provider request expected"))) as client:
        b=SubscriptionLifecycle("test",lambda p,c,a:a=="subscription:cancel_now",success_url="https://example.org/ok",cancel_url="https://example.org/no",client=client)
        with pytest.raises(PermissionError):b.cancel_now(1,"cus_demo","sub_demo",invoice_now=True)
