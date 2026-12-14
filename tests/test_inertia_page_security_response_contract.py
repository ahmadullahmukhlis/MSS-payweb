import pytest
from httpx import Response
from fastapi import FastAPI,Request
from fastapi.testclient import TestClient
from pyweb.inertia import Inertia
from pyweb.inertia_page_security_response_contract import assert_private_page
def test_contract():
    app=FastAPI()
    @app.get("/")
    def index(request:Request):return Inertia().render(request,"Home")
    assert_private_page(TestClient(app).get("/"))
    with pytest.raises(AssertionError):assert_private_page(Response(200))
