from pyweb.monitoring_http_slo_report import *
ROWS = [{"status": 200}, {"status": 503}]
def test_availability_error_budget():
    assert availability_error_budget(ROWS, target=0.5) == 0

def test_availability_error_rate():
    assert availability_error_rate(ROWS) == 0.5

def test_availability_grouped():
    assert len(availability_grouped([{"status": 200, "method": "GET"}], "method")) == 1

def test_availability_by_method():
    assert "GET" in availability_by_method([{"status": 200, "method": "GET"}])

def test_availability_by_route():
    assert "/" in availability_by_route([{"status": 200, "route": "/"}])

def test_availability_compare():
    assert availability_compare(ROWS, [{"status": 200}])["delta"] == 0.5

def test_availability_minimum_sample():
    assert not availability_minimum_sample(ROWS)["sufficient_sample"]

def test_availability_require():
    assert availability_require([{"status": 200}])["count"] == 1

def test_availability_burn_rate():
    assert availability_burn_rate(ROWS, target=0.5) == 1

def test_availability_recent():
    assert availability_recent(ROWS, 1)["availability"] == 0
