import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from pyweb.queue import Job
from pyweb.ops_queue_pressure import predicates, report


@pytest.fixture
def session():
    engine = create_engine("sqlite://")
    Job.__table__.create(engine)
    with Session(engine) as opened:
        yield opened
    engine.dispose()


BASE = {"id": 1, "name": "example", "payload": "example", "state": "pending", "attempts": 0, "available": 100010}


@pytest.mark.parametrize("metric, change", [
    ("overdue_retry", {"available": 99000, "attempts": 1}),
    ("expired_running", {"state": "running", "lease_until": 100000, "lease_token": "t"}),
    ("missing_lease", {"state": "running"}),
    ("orphan_step", {"chain_step": 1}),
    ("exhausted_pending", {"attempts": 4}),
])
def test_scope_and_classification(session, metric, change):
    baseline = Job(**BASE)
    affected = Job(**{**BASE, "id": 2, **change})
    session.add_all([baseline, affected])
    session.flush()
    query = Job.query(session)
    counts = report(query, now=100000)
    assert counts["total"] == 2
    assert counts[metric] == 1
    assert query.filter(predicates(now=100000)[metric]).get() == [affected]
    scoped = query.filter(Job.id == baseline.id)
    assert report(scoped, now=100000)[metric] == 0


def test_empty_and_bad_clock(session):
    query = Job.query(session)
    assert set(report(query, now=0).values()) == {0}
    with pytest.raises(ValueError):
        report(query, now=True)
