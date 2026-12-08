import pytest
from fastapi import FastAPI,Request
from fastapi.testclient import TestClient
from pyweb.inertia import Inertia
from pyweb.inertia_response_protocol_test_client import assert_page
def test_protocol():
    app=FastAPI()
    @app.get("/")
    def home(request:Request):return Inertia().render(request,"Home",{"title":"Home"})
    c=TestClient(app)
    assert assert_page(c.get("/",headers={"X-Inertia":"true"}),component="Home",required_props=["title"])["props"]["title"]=="Home"
    with pytest.raises(AssertionError):assert_page(c.get("/"),component="Home")
