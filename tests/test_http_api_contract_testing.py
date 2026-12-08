import pytest
from pydantic import BaseModel,ValidationError
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.http_api_contract_testing import assert_response,assert_private_response

class Payload(BaseModel):
    id:int

def test_contract():
    app=FastAPI()
    @app.get("/")
    def route():return {"id":1}
    response=TestClient(app).get("/")
    assert assert_response(response,Payload).id==1
    with pytest.raises(AssertionError):assert_response(response,Payload,status=201)
    with pytest.raises(AssertionError):assert_private_response(response)
    response.headers["cache-control"]="private, no-store"
    assert_private_response(response)
