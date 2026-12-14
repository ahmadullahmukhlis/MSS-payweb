from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb import Database
from pyweb.ecosystem_cli import install_schema
from pyweb.ecosystem_readiness import schema_report,readiness_router
def test_missing_schema_prevents_readiness(tmp_path):
    db=Database("sqlite:///"+str(tmp_path/"schema.db"))
    app=FastAPI();app.include_router(readiness_router(db,["passport"]))
    try:
        with TestClient(app) as client:
            assert client.get("/health/live").status_code==200
            assert client.get("/health/ready").status_code==503
            assert schema_report(db,["passport"])["differences"]==[{"table":"pyweb_machine_grants","reason":"missing_table"}]
            install_schema(db,"passport")
            assert client.get("/health/ready").json()=={"status":"ok"}
            assert schema_report(db,["passport"])["ready"]
    finally:db.engine.dispose()
