from fastapi import FastAPI,Depends
from fastapi.testclient import TestClient
from pyweb.database import Database,Model
from pyweb.auth import Auth,User
from pyweb.accounts import AccountState
from pyweb.auth_verified_email_dependency import verified_user
def test_verified():
    db=Database("sqlite://")
    for model in (User,AccountState):model.__table__.create(db.engine)
    auth=Auth(db)
    with db.transaction() as s:uid=User.create(s,email="a@example.org",password_hash="test").id
    app=FastAPI()
    app.dependency_overrides[auth.current_user]=lambda:{"id":uid}
    @app.get("/")
    def index(user=Depends(verified_user(auth))):return user
    client=TestClient(app)
    assert client.get("/").status_code==403
    with db.transaction() as s:s.add(AccountState(user_id=uid,verified=1))
    assert client.get("/").status_code==200
