import pytest
import httpx
from pyweb.inertia_response_protocol_test_client import *
def page():return {"component":"Home","props":{"name":"a","errors":{"email":"Required"}},"url":"/home","version":"v1","clearHistory":False,"encryptHistory":False}
def response(p=None):
    return httpx.Response(200,json=p or page(),headers={"X-Inertia":"true","Vary":"X-Inertia","Cache-Control":"no-store"})
def test_value():assert assert_prop_value(page(),"name","a")==page()
def test_absent():
    with pytest.raises(AssertionError):assert_absent_props(page(),["name"])
def test_url():assert assert_page_url(page(),"/home")==page()
def test_partial(monkeypatch):
    import pyweb.inertia_response_protocol_test_client as m
    monkeypatch.setattr(m,"get_page",lambda *a,**k:{**page(),"props":{"name":"a"}})
    assert assert_partial_reload(None,"/home",component="Home",props=["name"])["props"]=={"name":"a"}
def test_conflict():
    class Client:
        def get(self,*a,**k):return httpx.Response(409,headers={"X-Inertia-Location":"/home","Cache-Control":"no-store"})
    assert assert_version_conflict(Client(),"/home",stale_version="old",expected="/home")=="/home"
def test_mutation():
    class Client:
        def request(self,*a,**k):return httpx.Response(303,headers={"Location":"/home"})
    assert assert_mutation_redirect(Client(),"PATCH","/edit",target="/home")=="/home"
def test_bag():assert assert_validation_bag(page(),{"email":"Required"})==page()
def test_sequence():assert assert_navigation_sequence(None,[])==()
def test_cache():
    with pytest.raises(AssertionError):assert_no_sensitive_cache(httpx.Response(200,headers={"Cache-Control":"public, no-store"}))
def test_contract():assert assert_page_contract(response(),component="Home",version="v1",expected_url="/home")==page()
