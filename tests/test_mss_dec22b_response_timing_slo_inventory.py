from pyweb import http_response_timing as m
from starlette.responses import Response
import pytest
rows={'db':10,'app':20}

def test_timing_slo_policy():
    assert m.timing_slo_policy({'db':10},maximum_total=30)['maximum_total']==30

def test_timing_slo_report():
    assert m.timing_slo_report(rows,m.timing_slo_policy({'db':10},maximum_total=30))['ready']

def test_timing_slo_require():
    assert m.timing_slo_require(rows,m.timing_slo_policy({'db':10},maximum_total=30))['ready']

def test_timing_slo_fleet():
    assert m.timing_slo_fleet({'a':rows},{'a':m.timing_slo_policy({},maximum_total=30)})['a']['ready']

def test_timing_slo_gate():
    assert m.timing_slo_gate({'a':rows},{'a':m.timing_slo_policy({},maximum_total=30)})['a']['ready']

def test_timing_delta():
    assert m.timing_delta(rows,{'db':12})=={'db':2}

def test_timing_require_regression_budget():
    assert m.timing_require_regression_budget(rows,rows,0)==rows

def test_timing_policy_digest():
    assert len(m.timing_policy_digest(m.timing_slo_policy({},maximum_total=30)))==64

def test_timing_policy_verify():
    assert m.timing_policy_verify(m.timing_slo_policy({},maximum_total=30),m.timing_policy_digest(m.timing_slo_policy({},maximum_total=30)))['maximum_total']==30

def test_timing_checked_response():
    assert m.timing_checked_response(Response(),rows,m.timing_slo_policy({},maximum_total=30)).headers['server-timing']=='db;dur=10.000, app;dur=20.000'
