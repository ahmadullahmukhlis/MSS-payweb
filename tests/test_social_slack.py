import json,time
from urllib.parse import urlsplit,parse_qs
from types import SimpleNamespace
import httpx,jwt,pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.social import SocialConfig,SocialAttempt
from pyweb.social_slack import SlackLogin

def test_signed_slack_profile_and_nonce():
    private=rsa.generate_private_key(public_exponent=65537,key_size=2048)
    jwk=json.loads(jwt.algorithms.RSAAlgorithm.to_jwk(private.public_key()));jwk["kid"]="test"
    claims={"iss":"https://slack.com","sub":"U123","aud":"client","iat":int(time.time()),"exp":int(time.time())+60,
        "nonce":"expected","https://slack.com/team_id":"T123","email":"USER@example.test","email_verified":True}
    def handler(req):
        if req.method=="POST":
            assert req.url.path=="/api/openid.connect.token"
            assert b"client_secret=secret" in req.content
            return httpx.Response(200,json={"ok":True,"id_token":jwt.encode(claims,private,algorithm="RS256",headers={"kid":"test"})})
        assert req.url.path=="/openid/connect/keys"
        return httpx.Response(200,json={"keys":[jwk]})
    with httpx.Client(transport=httpx.MockTransport(handler)) as client:
        login=SlackLogin.__new__(SlackLogin);login.http=client
        conf=SocialConfig("client","secret","https://app.example.test/callback")
        assert login.profile("slack-openid",conf,"code","ignored","expected")==("T123:U123","user@example.test")
        with pytest.raises(ValueError):login.profile("slack-openid",conf,"code","ignored","wrong")
        claims["email_verified"]=False
        with pytest.raises(ValueError):login.profile("slack-openid",conf,"code","ignored","expected")

def test_start_binds_nonce_and_state(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"social.db"));SocialAttempt.__table__.create(db.engine)
    auth=SimpleNamespace(db=db,limiter=SimpleNamespace(allow=lambda key:True),sessions=SimpleNamespace(secure=False))
    with httpx.Client() as provider:
        login=SlackLogin(auth,{"slack-openid":SocialConfig("client","secret","https://app.example.test/callback")},http=provider)
        app=FastAPI();app.include_router(login.router)
        try:
            with TestClient(app) as c:
                res=c.get("/auth/social/slack-openid/start",follow_redirects=False)
                assert res.status_code==302
                parsed=urlsplit(res.headers["location"]);params=parse_qs(parsed.query)
                assert parsed.netloc=="slack.com" and params["nonce"][0] and params["state"][0]
                assert "code_challenge" not in params
                with db.transaction() as s:assert s.query(SocialAttempt).one().nonce==params["nonce"][0]
        finally:db.engine.dispose()
