import httpx,pytest
from pyweb.social import SocialConfig
from pyweb.social_linkedin import LinkedInLogin
def test_linkedin_userinfo_requires_verified_email():
    row={"sub":"person-1","email":"USER@example.test","email_verified":True}
    def handler(request):
        if request.method=="POST":
            assert request.url.host=="www.linkedin.com" and b"code_verifier=verifier" in request.content
            return httpx.Response(200,json={"access_token":"opaque","token_type":"Bearer"})
        assert request.url.host=="api.linkedin.com" and request.url.path=="/v2/userinfo"
        assert request.headers["Authorization"]=="Bearer opaque"
        return httpx.Response(200,json=row)
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        service=LinkedInLogin.__new__(LinkedInLogin);service.http=client
        config=SocialConfig("id","secret","https://app.example.test/callback")
        assert service.profile("linkedin-openid",config,"code","verifier","nonce")==("person-1","user@example.test")
        row.pop("email_verified")
        with pytest.raises(ValueError):service.profile("linkedin-openid",config,"code","verifier","nonce")
