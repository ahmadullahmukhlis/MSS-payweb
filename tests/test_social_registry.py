from types import SimpleNamespace
from urllib.parse import urlsplit,parse_qs
import httpx,pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.social import SocialConfig,SocialAttempt
from pyweb.social_registry import Socialite
from pyweb.social_slack import SlackLogin
from pyweb.social_linkedin import LinkedInLogin

def test_combined_registry_and_disabled_providers(tmp_path,monkeypatch):
    db=Database("sqlite:///"+str(tmp_path/"social.db"))
    SocialAttempt.__table__.create(db.engine)
    auth=SimpleNamespace(db=db,limiter=SimpleNamespace(allow=lambda key:True),sessions=SimpleNamespace(secure=False))
    names=("google","github","discord","gitlab","linkedin-openid","bitbucket","x","slack-openid","facebook")
    configs={n:SocialConfig("client","secret",f"https://app.example.test/auth/social/{n}/callback") for n in names}
    try:
        with httpx.Client() as client:
            with pytest.raises(TypeError):
                Socialite(auth,configs,graph_version="v27.0",http=client)
            service=Socialite(auth,configs,graph_version="v27.0",verify_email=lambda *a:False,http=client)
            assert set(service.endpoints)==set(names)
            app=FastAPI();app.include_router(service.router)
            with TestClient(app) as c:
                for name in names:
                    res=c.get(f"/auth/social/{name}/start",follow_redirects=False)
                    assert res.status_code==302
                    params=parse_qs(urlsplit(res.headers["location"]).query)
                    assert ("nonce" in params)==(name in ("google","slack-openid"))
                    assert ("code_challenge" in params)==(name!="slack-openid")
                assert c.get("/auth/social/unknown/start").status_code==404
            monkeypatch.setattr(SlackLogin,"profile",lambda *args:("slack","a@example.test"))
            monkeypatch.setattr(LinkedInLogin,"profile",lambda *args:("linkedin","b@example.test"))
            assert service.profile("slack-openid",configs["slack-openid"],"c","v","n")[0]=="slack"
            assert service.profile("linkedin-openid",configs["linkedin-openid"],"c","v","n")[0]=="linkedin"
            with pytest.raises(ValueError):service.profile("unknown",configs["google"],"c","v","n")
            service.close()
            assert not client.is_closed
    finally:db.engine.dispose()
