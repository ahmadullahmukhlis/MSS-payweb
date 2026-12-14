import pytest
from fastapi import FastAPI
from pyweb.frontend_api_operation_id_audit import audit_operation_ids,require_unique_operations
def test_audit():
    app=FastAPI()
    @app.get("/a",operation_id="same")
    def a():return {}
    @app.get("/b",operation_id="same")
    def b():return {}
    assert audit_operation_ids(app)=={"same":[("GET","/a"),("GET","/b")]}
    with pytest.raises(ValueError):require_unique_operations(app)
