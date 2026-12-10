import httpx
from types import SimpleNamespace
from pyweb.billing_stripe_portal_session import BillingPortal
def test_portal():
    def mock(request):
        assert request.url.path=="/v1/billing_portal/sessions"
        assert b"customer=cus_123" in request.content
        return httpx.Response(200,json={"url":"https://billing.stripe.com/p/session/test"})
    with httpx.Client(transport=httpx.MockTransport(mock)) as client:
        service=BillingPortal(SimpleNamespace(client=client,secret="synthetic"),"https://example.org/account")
        assert service.create("cus_123")["url"].startswith("https://billing.stripe.com/")
