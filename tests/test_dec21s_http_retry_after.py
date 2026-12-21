import pytest
from datetime import datetime,timezone,timedelta
from starlette.responses import Response
from pyweb import http_retry_after as r
T=datetime(2026,1,1,tzinfo=timezone.utc)
def test_scope(): assert r.retry_after_from_scope({"headers":[(b"retry-after",b"5")]})==5
def test_response(): assert r.retry_after_from_response(Response(headers={"Retry-After":"3"}))==3
def test_type(): assert r.retry_after_type("12")=="seconds"
def test_select(): assert r.retry_after_select(["1","5"])==5
def test_plan(): assert not r.retry_after_plan("5",now=T,deadline=T+timedelta(seconds=3))["admitted"]
def test_headers(): assert r.retry_after_headers(5)=={"Retry-After":"5"}
def test_unavailable(): assert r.retry_after_unavailable(3,status=429).status_code==429
def test_budget(): assert r.retry_after_remaining_budget("5",7)==2 and r.retry_after_remaining_budget("5",3) is None
def test_schedule(): assert r.retry_after_schedule(["5"],now=T)==(T+timedelta(seconds=5),)
def test_decision(): assert r.retry_after_client_decision(Response(status_code=503,headers={"Retry-After":"3"}),"GET")=={"retry":True,"delay":3}
