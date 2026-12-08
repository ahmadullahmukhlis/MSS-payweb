import pytest
from fastapi import FastAPI,HTTPException
from fastapi.testclient import TestClient
from pyweb.http_api_error_contract_test import assert_error

def test_contract():
    app=FastAPI()
    @app.get("/")
    def denied():raise HTTPException(403,detail={"secret":"synthetic"})
    response=TestClient(app).get("/")
    assert_error(response,status=403)
    with pytest.raises(AssertionError):assert_error(response,status=403,forbidden_fields=["secret"])
