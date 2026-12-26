import pytest
from fastapi import FastAPI,Request
from fastapi.testclient import TestClient
from pyweb import Database,Model
from pyweb.auth import Auth
from pyweb.session_flash import SessionFlash
from pyweb.session_flash_api import install_public_flash

def test_public_flash_isolation_and_consumption(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"flash.db"))
    try:
        auth=Auth(db,spa_sessions=True,secure_cookies=False)
        Model.metadata.create_all(db.engine)
        app=FastAPI();app.include_router(auth.router)
        flash=SessionFlash(auth.sessions)
        assert install_public_flash(app,auth,public_keys=("notice","errors"),service=flash)
        assert not install_public_flash(app,auth,public_keys=("notice","errors"),service=flash)
        with pytest.raises(ValueError):install_public_flash(app,auth,public_keys=("private",),service=flash)
        @app.post("/seed")
        def seed(request:Request):
            flash.put_many(request,{"notice":None,"errors":{"field":"required"},"private":"server only"})
            return {"ok":True}
        with TestClient(app) as one,TestClient(app) as two:
            def login(client,email):
                r=client.post("/auth/session/register",json={"email":email,"password":"example-password-123"})
                assert r.status_code==201
                return {"X-CSRF-Token":r.json()["csrf_token"]}
            a=login(one,"one@example.test");b=login(two,"two@example.test")
            p="/api/account/flash"
            assert one.post("/seed",headers=a).status_code==200
            body={"names":["notice","errors"]}
            assert one.post(p+"/peek",json=body).status_code==403
            assert two.post(p+"/peek",json=body,headers=b).json()=={"data":{}}
            assert one.post(p+"/peek",json={"names":["private"]},headers=a).status_code==403
            assert one.post(p+"/consume",json={"names":["notice","notice"]},headers=a).status_code==422
            assert one.post(p+"/presence",json=body,headers=a).json()=={"present":["notice","errors"],"missing":[]}
            assert one.post(p+"/forget",json={"names":["errors"],"confirmed":False},headers=a).status_code==403
            result=one.post(p+"/consume",json=body,headers=a)
            assert result.json()=={"data":{"notice":None,"errors":{"field":"required"}}}
            assert result.headers["cache-control"]=="private, no-store"
            assert one.post(p+"/consume",json=body,headers=a).json()=={"data":{}}
            assert one.get(p+"/consume").status_code==405
            assert one.post(p+"/peek",json=body,headers={**a,"Authorization":"Bearer "+"a"*43}).status_code==401
    finally:db.dispose()
