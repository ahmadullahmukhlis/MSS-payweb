from fastapi import FastAPI,Header
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.passport_machine import MachineCredentials,MachineClient,MachineGrant
from pyweb.passport_machine_admin import MachineClientAdmin
from pyweb.passport_machine_admin_api import admin_router
def test_operator_revocation_scope(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"machine.db"));MachineGrant.__table__.create(db.engine)
    config=MachineClient("a"*64,frozenset({"read"}))
    credentials=MachineCredentials(db,{"a":config,"b":config},None)
    service=MachineClientAdmin(credentials,lambda u,c,a:u==1 and c=="a")
    app=FastAPI()
    def current(x_user:int=Header(0)):return x_user
    app.include_router(admin_router(service,current))
    try:
        token=credentials.issue("a",["read"])["access_token"];credentials.issue("b",["read"])
        with TestClient(app) as c:
            assert c.get("/oauth/machine/admin/a").status_code==403
            h={"x-user":"1"}
            r=c.get("/oauth/machine/admin/a",headers=h)
            assert r.json()["active_tokens"]==1 and token not in r.text
            assert c.delete("/oauth/machine/admin/b/tokens",headers=h).status_code==403
            assert c.delete("/oauth/machine/admin/a/tokens",headers=h).json()=={"revoked":1}
            assert c.get("/oauth/machine/admin/a",headers=h).json()["active_tokens"]==0
            assert service.credentials.db is db
    finally:db.engine.dispose()
