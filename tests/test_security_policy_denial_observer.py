from fastapi import FastAPI,Depends
from fastapi.testclient import TestClient
from pyweb.auth import Auth
from pyweb.database import Database
from pyweb.security_policy_denial_observer import audited_authorization
def test_denial():
    auth=Auth(Database("sqlite://"))
    records=[]
    app=FastAPI()
    app.dependency_overrides[auth.current_user]=lambda:{"id":7}
    @app.get("/")
    def index(user=Depends(audited_authorization(auth,lambda s,u:False,records.append,action="report.read"))):return user
    assert TestClient(app).get("/").status_code==403
    assert records==[{"user_id":7,"action":"report.read","result":"denied"}]
