import pytest
from pyweb import inertia_response_protocol_test_client as m
import httpx
def page(**changes):
    return {"component":"Home","props":{"items":[]},"url":"/home","version":"1","clearHistory":False,"encryptHistory":False,**changes}
def response(data=None,**kw):
    return httpx.Response(200,json=page() if data is None else data,headers={"X-Inertia":"true","Vary":"X-Inertia","Cache-Control":"no-store"},**kw)

def test_validate_page_envelope():
    with pytest.raises(AssertionError):m.validate_page_envelope(page(url="//external.example"))

def test_strict_page():
    assert m.strict_page(response(),component="Home",version="1")["url"]=="/home"

def test_request_headers():
    assert m.request_headers(version="1")["X-Inertia"]=="true"

def test_partial_headers():
    assert m.partial_headers("Home",["items"])["X-Inertia-Partial-Data"]=="items"

def test_assert_exact_props():
    with pytest.raises(AssertionError):m.assert_exact_props(page(),[])

def test_assert_history():
    assert m.assert_history(page(),encrypted=False,cleared=False)["component"]=="Home"

def test_assert_location():
    r=httpx.Response(409,headers={"X-Inertia-Location":"/home","Cache-Control":"no-store"});assert m.assert_location(r,"/home")=="/home"

def test_assert_redirect():
    assert m.assert_redirect(httpx.Response(303,headers={"location":"/home"}),"/home",mutation=True)=="/home"

def test_get_page():
    from fastapi import FastAPI,Request
    from fastapi.testclient import TestClient
    from pyweb.inertia import Inertia
    a=FastAPI()
    @a.get("/home")
    def home(request:Request):return Inertia().render(request,"Home",{"items":[]})
    assert m.get_page(TestClient(a),"/home",component="Home",props=["items"])["props"]=={"items":[]}

def test_page_report():
    assert m.page_report(page())["prop_names"]==("items",)
