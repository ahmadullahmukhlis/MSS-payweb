import pytest
from fastapi import FastAPI,Depends
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.passport_machine import MachineClient,MachineCredentials,MachineGrant
from pyweb.passport_machine_scope import require_machine_clients

def test_scope_and_client_allowlist(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"machine.db"))
    MachineGrant.__table__.create(db.engine)
    cfg=MachineClient("a"*64,frozenset({"read","write"}))
    service=MachineCredentials(db,{"a":cfg,"b":cfg},None)
    app=FastAPI()
    @app.get("/report")
    def report(p=Depends(require_machine_clients(service,["a"],"read"))):
        return {"client":p["client_id"]}
    def header(client,scope):
        return {"Authorization":"Bearer "+service.issue(client,[scope])["access_token"]}
    try:
        with TestClient(app) as c:
            assert c.get("/report").status_code==401
            assert c.get("/report",headers=header("b","read")).status_code==403
            assert c.get("/report",headers=header("a","write")).status_code==403
            assert c.get("/report",headers=header("a","read")).json()=={"client":"a"}
        with pytest.raises(ValueError):require_machine_clients(service,["missing"],"read")
    finally:db.engine.dispose()
