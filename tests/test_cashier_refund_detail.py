import pytest,httpx
from pyweb.billing_advanced import StripeBilling
from pyweb.cashier_refund_detail import refund_detail
def test_refund_requires_payment_ownership_and_sanitizes_response():
    calls=[]
    data={"id":"re_one","payment_intent":"pi_one","amount":100,"currency":"usd","status":"succeeded","created":1,"metadata":{"secret":"private"}}
    def handler(request):
        calls.append(request.url.path)
        if "/payment_intents/" in request.url.path:return httpx.Response(200,json={"id":"pi_one","customer":"cus_one"})
        return httpx.Response(200,json=data)
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        billing=StripeBilling("secret",lambda u,c,a:u==1 and c=="cus_one",success_url="https://example.test/success",cancel_url="https://example.test/cancel",client=client)
        with pytest.raises(PermissionError):refund_detail(billing,2,"cus_one","pi_one","re_one")
        assert not calls
        result=refund_detail(billing,1,"cus_one","pi_one","re_one")
        assert result["amount"]==100 and "metadata" not in result
        data["payment_intent"]="pi_other"
        with pytest.raises(PermissionError):refund_detail(billing,1,"cus_one","pi_one","re_one")
