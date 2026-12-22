import pytest
from datetime import datetime,timezone,timedelta
from starlette.responses import Response
from pyweb.http_cache_age import *
T=datetime(2026,1,1,tzinfo=timezone.utc)
M=transport_age_metadata(date=T,request_time=T,response_time=T)
def r(value):return Response(headers={"Cache-Control":value})
def test_metadata():assert M["age"]==0
def test_from():
    x=Response(headers={"Date":"Thu, 01 Jan 2026 00:00:00 GMT"});assert transport_age_from_response(x,request_time=T,response_time=T)==M
def test_age():assert transport_current_age(M,T+timedelta(seconds=1))==1
def test_header():assert transport_age_header(M,T)=="0"
def test_directives():assert transport_cache_directives(r("max-age=10"))=={"max-age":"10"}
def test_lifetime():assert transport_freshness_lifetime(r("max-age=10, s-maxage=3"),shared=True)==3
def test_decision():assert transport_cache_decision(r("no-cache, max-age=10"),M,T)["state"]=="revalidate"
def test_apply():assert transport_cache_apply(r("max-age=10"),M,T).headers["Age"]=="0"
def test_fresh():
    with pytest.raises(ValueError):transport_cache_require_fresh(r("no-store"),M,T)
def test_error():assert transport_cache_stale_if_error(r("max-age=0, stale-if-error=10"),M,T)
