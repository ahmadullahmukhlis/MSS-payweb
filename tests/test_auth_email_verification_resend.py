from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.auth import Auth,User
from pyweb.database import Database
from pyweb.accounts import AccountState,AccountAction
from pyweb.auth_email_verification_resend import resend_router
def test_resend():
    db=Database("sqlite://")
    for model in (User,AccountState,AccountAction):model.__table__.create(db.engine)
    auth=Auth(db)
    with db.transaction() as s:uid=User.create(s,email="resend@example.org",password_hash="test").id
    sent=[]
    app=FastAPI()
    app.include_router(resend_router(auth,lambda email,token:sent.append((email,token))))
    app.dependency_overrides[auth.current_user]=lambda:{"id":uid}
    assert TestClient(app).post("/auth/email/resend").status_code==202
    assert len(sent)==1 and sent[0][0]=="resend@example.org"
    auth.accounts.verify_email(sent[0][1])
    assert TestClient(app).post("/auth/email/resend").status_code==202
    assert len(sent)==1
