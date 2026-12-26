from fastapi import FastAPI,Request
from fastapi.testclient import TestClient
from pyweb import Database,Model
from pyweb.auth import Auth
from pyweb.session_flash_install import install_flash_from_env

def test_reviewed_consumption_rejects_changed_snapshot(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"flash.db"))
    try:
        auth=Auth(db,spa_sessions=True,secure_cookies=False)
        Model.metadata.create_all(db.engine)
        app=FastAPI();app.include_router(auth.router)
        service=install_flash_from_env(app,auth,environ={"PYWEB_PUBLIC_FLASH":"true","PYWEB_PUBLIC_FLASH_KEYS":"notice,other","PYWEB_PUBLIC_FLASH_REVIEWED":"true"})
        @app.post("/seed/{value}")
        def seed(value:str,request:Request):
            service.put_many(request,{"notice":value,"other":None,"private":"secret"})
            return {"ok":True}
        with TestClient(app) as c:
            response=c.post("/auth/session/register",json={"email":"one@example.test","password":"example-password-123"})
            assert response.status_code==201
            headers={"X-CSRF-Token":response.json()["csrf_token"]}
            p="/api/account/flash"
            c.post("/seed/first",headers=headers)
            names=["notice","other"]
            assert c.post(p+"/review",json={"names":names}).status_code==403
            assert c.post(p+"/review",json={"names":["private"]},headers=headers).status_code==403
            review=c.post(p+"/review",json={"names":names},headers=headers).json()
            assert review["data"]=={"notice":"first","other":None}
            body={"names":names,"version":review["version"],"confirmed":True}
            c.post("/seed/second",headers=headers)
            assert c.post(p+"/consume-reviewed",json=body,headers=headers).status_code==409
            review=c.post(p+"/review",json={"names":names},headers=headers).json()
            body["version"]=review["version"]
            assert c.post(p+"/consume-reviewed",json={**body,"confirmed":False},headers=headers).status_code==403
            result=c.post(p+"/consume-reviewed",json=body,headers=headers)
            assert result.json()=={"data":{"notice":"second","other":None},"removed":2}
            assert c.post(p+"/consume-reviewed",json=body,headers=headers).status_code==409
            assert c.post(p+"/review",json={"names":names},headers=headers).json()["missing"]==names
    finally:db.dispose()
