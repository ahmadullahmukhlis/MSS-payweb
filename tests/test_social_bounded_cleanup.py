from types import SimpleNamespace
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.social import SocialAttempt,SocialLogin,SocialConfig

def test_login_start_limits_expired_attempt_cleanup(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"attempts.db"))
    SocialAttempt.__table__.create(db.engine)
    auth=SimpleNamespace(db=db,limiter=SimpleNamespace(allow=lambda *a:True),sessions=SimpleNamespace(secure=False))
    login=SocialLogin(auth,{"github":SocialConfig("id","secret","https://example.test/callback")})
    app=FastAPI();app.include_router(login.router)
    try:
        with db.transaction() as s:
            s.add_all([SocialAttempt(state_digest=f"{i:064x}",browser_digest="b"*64,provider="github",verifier="v",nonce="n",expires=1) for i in range(120)])
        with TestClient(app) as c:
            assert c.get("/auth/social/github/start",follow_redirects=False).status_code==302
            assert c.get("/auth/social/github/callback",params={"state":"bad","code":"test"}).status_code==400
        with db.transaction() as s:assert s.query(SocialAttempt).count()==21
    finally:login.http.close();db.engine.dispose()
