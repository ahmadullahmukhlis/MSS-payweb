import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.reactive import Components
from pyweb.reactive_component_response_test_contract import assert_component
def test_component():
    c=Components(lambda u,n:True)
    c.register("Greeting","Hello {{ name }}",lambda u:{"name":"Ada"},{})
    app=FastAPI()
    app.include_router(c.router(lambda:{"id":1}))
    response=TestClient(app).get("/components/Greeting")
    assert assert_component(response,contains=["Hello Ada"])=="Hello Ada"
    with pytest.raises(AssertionError):assert_component(response,contains=["Missing"])
