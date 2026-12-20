import pytest
from pyweb import http_request_timing_middleware as m
import asyncio
def rows():return [{"method":"GET","route":"/users","status":200,"completed":True,"elapsed_ms":10},{"method":"GET","route":"/users","status":500,"completed":True,"elapsed_ms":30}]

def test_validate_observation():
    with pytest.raises(ValueError):m.validate_observation({**rows()[0],"elapsed_ms":-1})

def test_validate_observations():
    assert len(m.validate_observations(rows()))==2

def test_mean_latency():
    assert m.mean_latency(rows())==20

def test_percentile_latency():
    assert m.percentile_latency(rows(),95)==30

def test_status_counts():
    assert m.status_counts(rows())=={200:1,500:1}

def test_incomplete_count():
    assert m.incomplete_count([{**rows()[0],"completed":False}])==1

def test_slow_requests():
    assert len(m.slow_requests(rows(),20))==1

def test_timing_report():
    assert m.timing_report(rows())["p95_ms"]==30

def test_route_reports():
    assert m.route_reports(rows())[("GET","/users")]["count"]==2

def test_TimingRecorder():
    r=m.TimingRecorder(1);r(rows()[0]);r(rows()[1]);assert r.report()["dropped"]==1 and r.report()["mean_ms"]==30
