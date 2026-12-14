from fastapi import FastAPI,Depends
from fastapi.testclient import TestClient
from pyweb.database import Database
from pyweb.security import digest
from pyweb.passport_machine import MachineClient,MachineCredentials,MachineGrant

def test_scoped_machine_grant_and_revocation():
    db=Database("sqlite://")
    MachineGrant.__table__.create(db.engine)
    limiter=type("Limiter",(),{"allow":lambda self,key:True})()
    service=MachineCredentials(db,{"service":MachineClient(digest("x"*43),frozenset({"read"}))},limiter)
    app=FastAPI()
    app.include_router(service.router)
    @app.get("/read")
    def read(identity=Depends(service.require("read"))): return identity
    @app.get("/write")
    def write(identity=Depends(service.require("write"))): return identity
    client=TestClient(app)
    params={"grant_type":"client_credentials","scope":"read"}
    response=client.post("/oauth/machine/token",data=params,auth=("service","x"*43))
    assert response.status_code==200
    raw=response.json()["access_token"]
    headers={"Authorization":"Bearer "+raw}
    assert client.get("/read",headers=headers).json()["client_id"]=="service"
    assert client.get("/write",headers=headers).status_code==403
    assert client.post("/oauth/machine/token",data={**params,"scope":"write"},auth=("service","x"*43)).status_code==400
    assert client.post("/oauth/machine/revoke",data={"token":raw},auth=("service","x"*43)).status_code==200
    assert client.get("/read",headers=headers).status_code==401
