import pytest
from pyweb.advanced import Metrics

@pytest.fixture
def metrics():
    m = Metrics()
    m.record("/items", "GET", 200, 0.1)
    m.record("/items", "GET", 500, 0.3)
    m.record("/items", "POST", 400, 0.2)
    m.record("/users", "GET", 200, 0.4)
    return m


def test_request_count(metrics):
    assert metrics.request_count() == 4

def test_status_counts(metrics):
    assert metrics.status_counts() == {200: 2, 400: 1, 500: 1}

def test_method_counts(metrics):
    assert metrics.method_counts() == {"GET": 3, "POST": 1}

def test_route_counts(metrics):
    assert metrics.route_counts() == {"/items": 3, "/users": 1}

def test_mean_duration(metrics):
    assert metrics.mean_duration() == pytest.approx(0.25)

def test_server_error_rate(metrics):
    assert metrics.server_error_rate() == 0.25

def test_client_error_rate(metrics):
    assert metrics.client_error_rate() == 0.25

def test_route_report(metrics):
    assert metrics.route_report("/items") == {"count": 3, "mean_seconds": pytest.approx(0.2), "server_errors": 1}

def test_top_routes(metrics):
    assert metrics.top_routes(limit=1) == (("/items", 3),)

def test_slo_report(metrics):
    assert metrics.slo_report(max_mean_seconds=1, max_server_error_rate=0.2)["within_budget"] is False

def test_empty_metrics():
    m = Metrics()
    assert m.mean_duration() is None
    assert m.slo_report(max_mean_seconds=1, max_server_error_rate=0.1)["within_budget"] is None
