from datetime import datetime,timedelta,timezone
import pytest
from starlette.responses import Response
from pyweb.http_cache_age import transport_request_decision,transport_request_apply

BASE=datetime(2026,1,1,tzinfo=timezone.utc)
META={"date":BASE,"request_time":BASE,"response_time":BASE,"age":0}

def response(control="public, max-age=60",**headers):
    return Response("ok",headers={"Cache-Control":control,**headers})
def decide(r,age=10,**opts):
    return transport_request_decision(r,META,BASE+timedelta(seconds=age),**opts)

def test_fresh_get_head():
    for method in ("GET","HEAD"):assert decide(response(),method=method)["state"]=="fresh"

def test_non_get_and_partial_response():
    assert not decide(response(),method="POST")["serve"]
    r=response();r.status_code=206
    assert not decide(r)["serve"]

def test_request_no_cache_and_no_store():
    for control in ("no-cache","no-store"):assert decide(response(),request_control=control)["state"]=="origin"

def test_only_if_cached():
    assert decide(response(),age=61,request_control="only-if-cached")["state"]=="gateway-timeout"

def test_fractional_age_and_min_fresh():
    assert not decide(response(),age=10.1,request_control="max-age=10")["serve"]
    assert not decide(response(),age=50.1,request_control="min-fresh=10")["serve"]

def test_explicit_stale_allowance():
    assert decide(response(),age=65,request_control="max-stale=5")["state"]=="max-stale"
    assert not decide(response(),age=66,request_control="max-stale=5")["serve"]

def test_must_revalidate_blocks_stale():
    assert not decide(response("public,max-age=60,must-revalidate"),age=65,request_control="max-stale")["serve"]

def test_shared_authentication_and_cookies():
    assert not decide(response("max-age=60"),shared=True,authenticated=True)["serve"]
    assert decide(response(),shared=True,authenticated=True)["serve"]
    assert not decide(response(**{"Set-Cookie":"session=x"}),shared=True)["serve"]

def test_origin_failure_and_background():
    r=response("public,max-age=60,stale-if-error=10,stale-while-revalidate=10")
    assert decide(r,age=65,origin_error=True)["state"]=="stale-if-error"
    assert decide(r,age=65)["state"]=="stale-while-revalidate"
    assert not decide(r,age=65,request_control="only-if-cached")["serve"]

def test_apply_only_admitted():
    r=response()
    transport_request_apply(r,META,BASE+timedelta(seconds=1.5))
    assert r.headers["Age"]=="2"
    with pytest.raises(ValueError):transport_request_apply(r,META,BASE,request_control="no-cache")
