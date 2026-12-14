import httpx,pytest
from types import SimpleNamespace
from pyweb.social_discord import DiscordSocialLogin

def test_discord_profile_requires_verified_email():
    calls=[]
    verified=[True]
    def handler(request):
        calls.append(request)
        if request.method=="POST":
            assert b"code_verifier=verifier" in request.content
            return httpx.Response(200,json={"token_type":"Bearer","access_token":"test_token"})
        assert request.headers["Authorization"]=="Bearer test_token"
        return httpx.Response(200,json={"id":"1234","email":"User@example.org","verified":verified[0]})
    client=object.__new__(DiscordSocialLogin)
    conf=SimpleNamespace(client_id="client",client_secret="secret",callback="https://example.org/callback")
    with httpx.Client(transport=httpx.MockTransport(handler)) as http:
        client.http=http
        assert client.profile("discord",conf,"code","verifier","nonce")==("1234","user@example.org")
        verified[0]=False
        with pytest.raises(ValueError): client.profile("discord",conf,"code","verifier","nonce")
    assert len(calls)==4
