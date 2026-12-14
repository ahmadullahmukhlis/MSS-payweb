import httpx,pytest
from pyweb.billing_payment_intents import IntentBilling

def test_intent_lifecycle_and_secret_visibility():
    state={"id":"pi_demo","customer":"cus_demo","status":"requires_action","amount":500,"currency":"usd","client_secret":"pi_demo_secret_test"}
    def handler(req):
        if req.method=="POST":
            assert req.headers["idempotency-key"]
            if req.url.path.endswith("/cancel"):state["status"]="canceled"
            if req.url.path.endswith("/setup_intents"):
                return httpx.Response(200,json={"id":"seti_demo","customer":"cus_demo","status":"requires_payment_method","client_secret":"seti_demo_secret_test"})
        return httpx.Response(200,json=state)
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        b=IntentBilling("test",lambda p,c,a:p==1,success_url="https://example.org/ok",cancel_url="https://example.org/no",client=client)
        payment=b.create_payment(1,"cus_demo",amount=500,currency="usd",request_id="create")
        assert payment["requires_action"] and payment["client_secret"]=="pi_demo_secret_test"
        assert "client_secret" not in b.retrieve(1,"cus_demo","pi_demo")
        assert b.retrieve(1,"cus_demo","pi_demo",confirmation=True)["client_secret"]==payment["client_secret"]
        with pytest.raises(PermissionError):b.retrieve(2,"cus_demo","pi_demo",confirmation=True)
        with pytest.raises(PermissionError):b.retrieve(1,"cus_other","pi_demo")
        assert b.create_setup(1,"cus_demo",request_id="setup")["id"]=="seti_demo"
        assert b.cancel_intent(1,"cus_demo","pi_demo",request_id="cancel")["status"]=="canceled"
        assert "client_secret" not in b.retrieve(1,"cus_demo","pi_demo",confirmation=True)
