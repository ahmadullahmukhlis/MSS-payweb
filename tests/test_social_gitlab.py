import httpx,pytest
from pyweb.social import SocialConfig
from pyweb.social_gitlab import GitLabLogin
def test_confirmed_profile_and_no_redirects():
    row={"id":7,"email":"User@example.test","state":"active","confirmed_at":"2026-01-01T00:00:00Z"}
    def handler(req):
        if req.method=="POST":return httpx.Response(200,json={"access_token":"test"})
        assert req.headers["authorization"]=="Bearer test"
        return httpx.Response(200,json=row)
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        service=GitLabLogin.__new__(GitLabLogin);service.http=client
        conf=SocialConfig("client","secret","https://example.test/callback")
        assert service.profile("gitlab",conf,"code","verifier","nonce")==("7","user@example.test")
        row["confirmed_at"]=None
        with pytest.raises(ValueError):service.profile("gitlab",conf,"code","verifier","nonce")
