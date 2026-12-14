import pytest,httpx
from pyweb.social import SocialConfig
from pyweb.social_bitbucket import BitbucketLogin
def test_bitbucket_requires_confirmed_primary_email():
    email={"is_primary":True,"is_confirmed":True,"email":"User@example.test"}
    def handler(request):
        if request.method=="POST":
            assert request.headers["Authorization"].startswith("Basic ")
            return httpx.Response(200,json={"token_type":"bearer","access_token":"opaque"})
        if request.url.path=="/2.0/user":
            return httpx.Response(200,json={"uuid":"{12345678-1234-1234-1234-123456789abc}"})
        assert request.url.path=="/2.0/user/emails"
        return httpx.Response(200,json={"values":[email]})
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        service=BitbucketLogin.__new__(BitbucketLogin);service.http=client
        config=SocialConfig("id","secret","https://app.example.test/callback")
        assert service.profile("bitbucket",config,"code","verifier","nonce")==("12345678-1234-1234-1234-123456789abc","user@example.test")
        email["is_confirmed"]=False
        with pytest.raises(ValueError):service.profile("bitbucket",config,"code","verifier","nonce")
