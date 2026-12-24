from types import SimpleNamespace
import httpx
import pytest
from pyweb.billing_advanced import BillingError
from pyweb.billing_stripe_portal_session import BillingPortal

def portal(client):
    return BillingPortal(SimpleNamespace(client=client,secret="synthetic"),"https://example.test/account")

@pytest.mark.parametrize("url",["http://example.test","https://user@example.test","https://example.test:444",
                                 "https://example.test/#fragment"])
def test_return_url_validation(url):
    with pytest.raises(ValueError):BillingPortal(None,url)

def test_valid_portal_and_identity_encoding():
    def handler(request):
        assert request.headers["accept-encoding"]=="identity"
        return httpx.Response(200,json={"customer":"cus_123","url":"https://billing.stripe.com/p/session/test"})
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        assert portal(client).create("cus_123")["url"].startswith("https://billing.stripe.com/")

@pytest.mark.parametrize("status,row",[(302,{}),(200,{"url":"https://evil.test/"}),
    (200,{"url":"https://billing.stripe.com/test","customer":"cus_other"}),
    (200,{"url":"https://billing.stripe.com:444/test"})])
def test_unconfirmed_delivery_is_sanitized_and_not_retried(status,row):
    calls=[]
    def handler(request):
        calls.append(request)
        return httpx.Response(status,json=row,headers={"location":"https://evil.test/"})
    with httpx.Client(transport=httpx.MockTransport(handler),follow_redirects=True) as client:
        with pytest.raises(BillingError,match="could not be confirmed"):portal(client).create("cus_123")
    assert len(calls)==1

@pytest.mark.parametrize("content",[b"x"*65537,b'{"url":"https://billing.stripe.com/a","url":"https://billing.stripe.com/b"}'])
def test_bounded_strict_json(content):
    with httpx.Client(transport=httpx.MockTransport(lambda r:httpx.Response(200,content=content))) as client:
        with pytest.raises(BillingError):portal(client).create("cus_123")
