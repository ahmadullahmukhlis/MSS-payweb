import httpx,pytest
from pyweb.social import SocialLogin,SocialConfig
def test_provider_token_and_profile_fail_closed():
    data={"access_token":"opaque","token_type":"bearer"}
    addresses=[{"email":"a@example.test","verified":True,"primary":True}]
    calls=[]
    def handler(request):
        calls.append(request.url.host)
        if request.method=="POST":
            return httpx.Response(200,json=data)
        if request.url.path=="/user":
            return httpx.Response(200,json={"id":1})
        return httpx.Response(200,json=addresses)
    conf=SocialConfig("client","private-secret","https://app.example.test/callback")
    assert "private-secret" not in repr(conf)
    with httpx.Client(transport=httpx.MockTransport(handler),follow_redirects=True) as c:
        service=SocialLogin.__new__(SocialLogin);service.http=c
        assert service.profile("github",conf,"code","verifier","nonce")==("1","a@example.test")
        addresses.append({"email":"b@example.test","verified":True,"primary":True})
        with pytest.raises(ValueError):service.profile("github",conf,"code","verifier","nonce")
        data["access_token"]="bad token"
        with pytest.raises(ValueError):service.profile("github",conf,"code","verifier","nonce")
        assert calls[-1]=="github.com"

def test_redirect_does_not_leak_oauth_exchange():
    calls=[]
    def handler(request):
        calls.append(request.url.host)
        return httpx.Response(307,headers={"Location":"https://other.example.test/redirect"})
    with httpx.Client(transport=httpx.MockTransport(handler),follow_redirects=True) as c:
        service=SocialLogin.__new__(SocialLogin);service.http=c
        with pytest.raises(httpx.HTTPStatusError):
            service.profile("github",SocialConfig("id","secret","https://app.example.test/callback"),"code","verifier","nonce")
    assert calls==["github.com"]
