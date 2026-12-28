import pytest
from fastapi import FastAPI
from pyweb.frontend_api_operation_id_audit import audit_operation_ids,require_unique_operations
def test_audit():
    app=FastAPI()
    @app.get("/a",operation_id="same")
    def a():return {}
    @app.get("/b",operation_id="same")
    def b():return {}
    with pytest.warns(UserWarning,match="Duplicate Operation ID same"):
        assert audit_operation_ids(app)=={"same":[("GET","/a"),("GET","/b")]}
    with pytest.raises(ValueError,match="Duplicate OpenAPI operation IDs"):require_unique_operations(app)
