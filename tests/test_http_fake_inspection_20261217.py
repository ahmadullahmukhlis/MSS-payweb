import pytest
from pyweb import http_service_fake_transport as m
import httpx

def fake():
    return m.HttpFake("https://example.com")

def send(f,method="GET",path="/x",**kwargs):
    return f.client.request(method,"https://example.com"+path,**kwargs)

def test_request_count():
    with fake() as f:
        f.respond("GET","/x");send(f);assert f.request_count("GET","/x")==1

def test_matching_requests():
    with fake() as f:
        f.respond("GET","/x");send(f);assert len(f.matching_requests("POST"))==0

def test_assert_requested():
    with fake() as f:
        f.respond("GET","/x");send(f);f.assert_requested("GET","/x")

def test_assert_not_requested():
    with fake() as f:
        f.assert_not_requested("GET","/x")

def test_last_request():
    with fake() as f:
        f.respond("GET","/x");send(f);assert f.last_request().url.path=="/x"

def test_assert_header():
    with fake() as f:
        f.respond("GET","/x");send(f,headers={"X-Test":"yes"});f.assert_header("GET","/x","X-Test","yes")

def test_assert_json():
    with fake() as f:
        f.respond("POST","/x");send(f,"POST",json={"x":1});f.assert_json("POST","/x",{"x":1})

def test_assert_sequence():
    with fake() as f:
        f.respond("GET","/x");send(f);f.assert_sequence(("GET","/x"))

def test_respond_sequence():
    with fake() as f:
        f.respond_sequence("GET","/x",[(503,None),(200,{"ok":True})]);assert send(f).status_code==503 and send(f).json()=={"ok":True}

def test_clear_requests():
    with fake() as f:
        f.respond("GET","/x");send(f);f.clear_requests();assert f.request_count()==0
