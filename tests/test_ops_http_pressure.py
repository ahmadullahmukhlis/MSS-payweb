import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from pyweb.request_diagnostics import RequestEntry
from pyweb.ops_http_pressure import predicates, report


@pytest.fixture
def session():
    engine = create_engine("sqlite://")
    RequestEntry.__table__.create(engine)
    with Session(engine) as opened:
        yield opened
    engine.dispose()


BASE = {"id": 1, "request_id": "example", "route": "example", "method": "GET", "status": 200, "duration_ms": 20, "queries": 2, "incomplete": False, "recorded": 99990}


@pytest.mark.parametrize("metric, change", [
    ("slow_success", {"duration_ms": 2200}),
    ("query_heavy_read", {"queries": 120}),
    ("truncated_success", {"incomplete": True}),
    ("recent_server_error", {"status": 503}),
    ("recent_throttle", {"status": 429}),
])
def test_scope_and_classification(session, metric, change):
    baseline = RequestEntry(**BASE)
    affected = RequestEntry(**{**BASE, "request_id": "other", "id": 2, **change})
    session.add_all([baseline, affected])
    session.flush()
    query = RequestEntry.query(session)
    counts = report(query, now=100000)
    assert counts["total"] == 2
    assert counts[metric] == 1
    assert query.filter(predicates(now=100000)[metric]).get() == [affected]
    scoped = query.filter(RequestEntry.id == baseline.id)
    assert report(scoped, now=100000)[metric] == 0


def test_empty_and_bad_clock(session):
    query = RequestEntry.query(session)
    assert set(report(query, now=0).values()) == {0}
    with pytest.raises(ValueError):
        report(query, now=True)
