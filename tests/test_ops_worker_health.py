import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from pyweb.queue_supervision import Worker
from pyweb.ops_worker_health import predicates, report


@pytest.fixture
def session():
    engine = create_engine("sqlite://")
    Worker.__table__.create(engine)
    with Session(engine) as opened:
        yield opened
    engine.dispose()


BASE = {"id": "example", "state": "idle", "paused": False, "started": 98000, "seen": 99999, "expires": 100100}


@pytest.mark.parametrize("metric, change", [
    ("lost_busy", {"state": "busy", "expires": 99999}),
    ("lost_idle", {"expires": 100000}),
    ("pause_pending", {"paused": True}),
    ("heartbeat_lag", {"seen": 99500}),
    ("invalid_clock", {"seen": 100010}),
])
def test_scope_and_classification(session, metric, change):
    baseline = Worker(**BASE)
    affected = Worker(**{**BASE, "id": "second", **change})
    session.add_all([baseline, affected])
    session.flush()
    query = Worker.query(session)
    counts = report(query, now=100000)
    assert counts["total"] == 2
    assert counts[metric] == 1
    assert query.filter(predicates(now=100000)[metric]).get() == [affected]
    scoped = query.filter(Worker.id == baseline.id)
    assert report(scoped, now=100000)[metric] == 0


def test_empty_and_bad_clock(session):
    query = Worker.query(session)
    assert set(report(query, now=0).values()) == {0}
    with pytest.raises(ValueError):
        report(query, now=True)
