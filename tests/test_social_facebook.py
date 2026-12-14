import httpx,pytest,hmac,hashlib
from pyweb.social import SocialConfig
from pyweb.social_facebook import FacebookLogin

def test_facebook_profile_does_not_imply_verified_mailbox():
    approved=set()
    def handler(req):
        if req.method=="POST":
            assert req.url.host=="graph.facebook.com"
            return httpx.Response(200,json={"access_token":"opaque","token_type":"bearer"})
        assert req.url.path=="/v27.0/me"
        assert req.url.params["appsecret_proof"]==hmac.new(b"secret",b"opaque",hashlib.sha256).hexdigest()
        return httpx.Response(200,json={"id":"123","email":"User@example.test","verified":True})
    with httpx.Client(transport=httpx.MockTransport(handler)) as c:
        service=FacebookLogin.__new__(FacebookLogin)
        service.http=c;service.graph_version="v27.0"
        service.endpoints={"facebook":("https://www.facebook.com/v27.0/dialog/oauth","https://graph.facebook.com/v27.0/oauth/access_token","email")}
        service.verify_email=lambda s,e:(s,e) in approved
        conf=SocialConfig("client","secret","https://example.test/callback")
        with pytest.raises(ValueError):service.profile("facebook",conf,"code","verifier","nonce")
        approved.add(("123","user@example.test"))
        assert service.profile("facebook",conf,"code","verifier","nonce")==("123","user@example.test")
