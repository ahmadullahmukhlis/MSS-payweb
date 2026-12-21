import pytest
from starlette.responses import Response
from pyweb import http_cache_control_policy as c
P=c.CacheControlPolicy
def test_parse():
    assert c.parse_cache_policy("public,max-age=10")==P(10,False)
    with pytest.raises(ValueError): c.parse_cache_policy("public,private")
def test_headers(): assert c.cache_policy_from_headers(["private","max-age=5"])==P(5)
def test_restrict(): assert c.cache_policy_restrict(P(5,False),P(10))==P(5)
def test_decision(): assert c.cache_policy_decision(P(10),3)["remaining"]==7
def test_authenticated(): assert c.cache_policy_authenticated(P(5,False)).private
def test_status(): assert c.cache_policy_for_status(P(10),500).no_store
def test_apply(): assert "no-store" in c.cache_policy_apply(Response(status_code=500),P(10)).headers["cache-control"]
def test_report(): assert c.cache_policy_report(Response(headers={"Cache-Control":"public, max-age=5"}),2)["fresh"]
def test_dependency():
    r=Response();c.cache_policy_dependency(P(5))(r);assert r.headers["cache-control"]=="private, max-age=5"
def test_compare(): assert c.cache_policy_compare(P(5),P(10))=={"max_age":(5,10)}
