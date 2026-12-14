from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.auth import Auth,User,Token
from pyweb.accounts import AccountState,AccountAction
from pyweb.fortify import fortify_router
class Limit:
    def __init__(self):self.keys=[]
    def allow(self,key):
        self.keys.append(key)
        return self.keys.count(key)==1
class Allow:
    def allow(self,key):return True
def test_verification_throttles_by_account_and_hides_delivery_errors(tmp_path,caplog):
    db=Database("sqlite:///"+str(tmp_path/"account.db"))
    for model in (User,Token,AccountState,AccountAction):model.__table__.create(db.engine)
    auth=Auth(db,secure_cookies=False);limit=Limit();calls=[]
    def deliver(*args):
        calls.append(args);raise RuntimeError("private delivery details")
    app=FastAPI();app.include_router(auth.router);app.include_router(fortify_router(auth,deliver,limiter=Allow(),account_limiter=limit))
    try:
        with TestClient(app) as c:
            token=c.post("/auth/register",json={"email":"user@example.test","password":"long-password-123"}).json()["access_token"]
            headers={"Authorization":"Bearer "+token}
            first=c.post("/account/email/send",headers=headers)
            second=c.post("/account/email/send",headers=headers)
            assert first.status_code==second.status_code==202 and first.json()==second.json()
            assert len(calls)==1 and limit.keys==["account:verify-email:1"]*2
            assert "private delivery details" not in caplog.text
    finally:db.engine.dispose()
