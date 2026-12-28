import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from pyweb.queue_history import QueueAttempt
from pyweb.ops_attempt_outcomes import predicates, report


@pytest.fixture
def session():
    engine = create_engine("sqlite://")
    QueueAttempt.__table__.create(engine)
    with Session(engine) as opened:
        yield opened
    engine.dispose()


BASE = {"id": 1, "worker": "example", "outcome": "done", "minute": 1666, "runtime_ms": 80}


@pytest.mark.parametrize("metric, change", [
    ("slow_failure", {"outcome": "failed", "runtime_ms": 15000}),
    ("recent_retries", {"outcome": "retried"}),
    ("instant_failures", {"outcome": "failed", "runtime_ms": 0}),
    ("slow_completions", {"runtime_ms": 12000}),
    ("invalid_history", {"minute": 1667}),
])
def test_scope_and_classification(session, metric, change):
    baseline = QueueAttempt(**BASE)
    affected = QueueAttempt(**{**BASE, "id": 2, **change})
    session.add_all([baseline, affected])
    session.flush()
    query = QueueAttempt.query(session)
    counts = report(query, now=100000)
    assert counts["total"] == 2
    assert counts[metric] == 1
    assert query.filter(predicates(now=100000)[metric]).get() == [affected]
    scoped = query.filter(QueueAttempt.id == baseline.id)
    assert report(scoped, now=100000)[metric] == 0


def test_empty_and_bad_clock(session):
    query = QueueAttempt.query(session)
    assert set(report(query, now=0).values()) == {0}
    with pytest.raises(ValueError):
        report(query, now=True)
