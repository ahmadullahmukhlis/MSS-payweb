import httpx,pytest
from pyweb.billing_saved_cards import SavedCards
from pyweb.billing_advanced import BillingError

def test_card_projection_and_off_session_authentication():
    card={"id":"pm_demo","customer":"cus_demo","type":"card","card":{"brand":"visa","last4":"4242","exp_month":12,"exp_year":2030,"fingerprint":"private"}}
    row={"id":"pi_demo","customer":"cus_demo","amount":500,"currency":"usd","payment_method":"pm_demo",
         "payment_method_types":["card"],"confirmation_method":"automatic","status":"requires_confirmation","client_secret":"pi_demo_secret_private"}
    calls=[]
    def handler(req):
        calls.append(req)
        if req.url.path=="/v1/payment_methods/pm_demo":return httpx.Response(200,json=card)
        if req.url.path=="/v1/payment_methods":return httpx.Response(200,json={"data":[card],"has_more":False})
        if req.url.path.endswith("/confirm"):
            assert req.headers["idempotency-key"]
            assert b"off_session=true" in req.content
            row["status"]="requires_action"
            return httpx.Response(402,json={"error":{"payment_intent":row}})
        return httpx.Response(200,json=row)
    with httpx.Client(transport=httpx.MockTransport(handler)) as provider:
        service=SavedCards("test",lambda p,c,a:p==1,success_url="https://example.org/ok",cancel_url="https://example.org/no",client=provider)
        assert service.cards(1,"cus_demo")["data"]==[{"id":"pm_demo","brand":"visa","last4":"4242","exp_month":12,"exp_year":2030}]
        with pytest.raises(PermissionError):service.card(1,"cus_other","pm_demo")
        payment=service.create_saved_payment(1,"cus_demo","pm_demo",amount=500,currency="usd",request_id="create")
        assert "client_secret" not in payment
        with pytest.raises(BillingError):service.confirm_off_session(1,"cus_demo","pi_demo","pm_demo",amount=501,currency="usd",request_id="wrong")
        result=service.confirm_off_session(1,"cus_demo","pi_demo","pm_demo",amount=500,currency="usd",request_id="confirm")
        assert result["status"]=="requires_action" and "client_secret" not in result
        assert service.confirm_off_session(1,"cus_demo","pi_demo","pm_demo",amount=500,currency="usd",request_id="confirm")==result
        assert sum(req.url.path.endswith("/confirm") for req in calls)==1

def test_detachment_refuses_customer_default():
    def handler(req):
        assert req.method=="GET"
        if req.url.path.endswith("/cus_demo"):
            return httpx.Response(200,json={"id":"cus_demo","invoice_settings":{"default_payment_method":"pm_demo"}})
        return httpx.Response(200,json={"id":"pm_demo","customer":"cus_demo","type":"card","card":{"brand":"visa","last4":"4242","exp_month":1,"exp_year":2030}})
    with httpx.Client(transport=httpx.MockTransport(handler)) as provider:
        service=SavedCards("test",lambda *a:True,success_url="https://example.org/ok",cancel_url="https://example.org/no",client=provider)
        with pytest.raises(ValueError):service.detach(1,"cus_demo","pm_demo",request_id="detach")
