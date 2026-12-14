import pytest,httpx
from pyweb.social import SocialConfig
from pyweb.social_x import XLogin

def test_x_confidential_pkce_and_confirmed_email():
    profile={"data":{"id":"123456","confirmed_email":"USER@example.test"}}
    def handler(req):
        if req.method=="POST":
            assert req.url.host=="api.x.com"
            assert req.url.path=="/2/oauth2/token"
            assert req.headers["Authorization"].startswith("Basic ")
            assert b"code_verifier=verifier" in req.content
            return httpx.Response(200,json={"token_type":"bearer","access_token":"opaque"})
        assert req.url.path=="/2/users/me"
        assert req.url.params["user.fields"]=="confirmed_email"
        assert req.headers["Authorization"]=="Bearer opaque"
        return httpx.Response(200,json=profile)
    with httpx.Client(transport=httpx.MockTransport(handler)) as c:
        service=XLogin.__new__(XLogin);service.http=c
        config=SocialConfig("client","secret","https://app.example.test/callback")
        assert service.profile("x",config,"code","verifier","nonce")==("123456","user@example.test")
        profile["data"].pop("confirmed_email")
        with pytest.raises(ValueError):service.profile("x",config,"code","verifier","nonce")
