import httpx,pytest
from pyweb.paddle_portal import Portal,portal_url
def test_portal_policy_and_link():
    customer="ctm_"+"a"*26
    def provider(req):
        assert req.method=="POST"
        return httpx.Response(200,json={"data":{"id":"cpls_"+"b"*26,"customer_id":customer,"urls":{"general":{"overview":"https://customer-portal.paddle.com/session?token=test"}}}})
    with httpx.Client(transport=httpx.MockTransport(provider)) as client:
        p=Portal("secret",{"pro":"pri_"+"a"*26},authorize=lambda u,c,a:u==1,client=client)
        with pytest.raises(PermissionError):p.create(2,customer)
        assert p.create(1,customer)["url"].startswith("https://customer-portal.paddle.com/")
    with pytest.raises(ValueError):portal_url("https://customer-portal.paddle.com.evil.test/")
