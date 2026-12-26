import time
from types import SimpleNamespace
import pytest
from fastapi import FastAPI,Header,HTTPException,Request
from fastapi.testclient import TestClient
from pyweb.database import Database
from pyweb.auth import User
from pyweb.accounts import AccountAction
from pyweb.recent_auth import RecentAuthentication
from pyweb.account_security_api import install_account_security

@pytest.fixture
def setup(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"actions.db"))
    User.__table__.create(db.engine)
    AccountAction.__table__.create(db.engine)
    with db.transaction() as s:
        s.add_all([User(id=i,email=f"{i}@example.test",password_hash="unused") for i in (1,2)])
        s.flush()
        s.add_all([AccountAction(user_id=i,digest=str(i)*64,purpose="verify-email",expires=int(time.time())+600) for i in (1,2)])
    def current(x_user:int=Header(1)):return {"id":x_user}
    def recent(x_user:int=Header(1),x_recent:str=Header("")):
        if x_recent!="yes":raise HTTPException(403,"Confirmation required")
        return {"id":x_user}
    auth=SimpleNamespace(db=db,current_user=current,recent_user=recent)
    auth.recent_auth=RecentAuthentication(auth,key=b"x"*32)
    app=FastAPI();install_account_security(app,auth)
    yield db,TestClient(app)
    db.dispose()

def test_exact_review_rejects_same_count_replacement(setup):
    db,c=setup
    p="/api/account/security/actions"
    headers={"Authorization":"Bearer "+"a"*43}
    body={"purposes":["verify-email"]}
    result=c.post(p+"/review",json=body,headers=headers)
    assert result.status_code==200
    review=result.json()
    assert review["total"]==1 and review["counts"]=={"verify-email":1}
    assert "1"*64 not in result.text
    cancel={"review":review["review"],"confirmed":True}
    assert c.post(p+"/cancel-reviewed",json=cancel,headers=headers).status_code==403
    confirm={**headers,"X-Recent":"yes"}
    assert c.post(p+"/cancel-reviewed",json=cancel,headers={**confirm,"X-User":"2"}).status_code==422
    assert c.post(p+"/cancel-reviewed",json=cancel,headers={**confirm,"Authorization":"Bearer "+"b"*43}).status_code==422
    with db.transaction() as s:
        old=s.get(AccountAction,"1"*64)
        s.delete(old);s.flush()
        s.add(AccountAction(user_id=1,digest="3"*64,purpose="verify-email",expires=int(time.time())+600))
    assert c.post(p+"/cancel-reviewed",json=cancel,headers=confirm).status_code==409
    updated=c.post(p+"/review",json=body,headers=headers).json()
    assert c.post(p+"/cancel-reviewed",json={"review":updated["review"],"confirmed":True},headers=confirm).json()=={"cancelled":1}
    with db.transaction() as s:assert s.get(AccountAction,"2"*64) is not None
    assert c.post(p+"/cancel-reviewed",json={"review":updated["review"],"confirmed":True},headers=confirm).status_code==409
