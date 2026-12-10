import json,pytest
from fastapi import FastAPI
from pyweb.frontend_api_contract_snapshot import contract_snapshot
def test_snapshot():
    app=FastAPI()
    @app.get("/public")
    def index():return {}
    @app.get("/internal")
    def internal():return {}
    first=contract_snapshot(app,paths=["/public"])
    assert set(json.loads(first["json"])["paths"])=={"/public"}
    assert first==contract_snapshot(app,paths=["/public"])
    with pytest.raises(ValueError):contract_snapshot(app,paths=["/missing"])
