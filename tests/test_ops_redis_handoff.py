import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from pyweb.redis_queue_outbox import RedisOutboxEntry
from pyweb.ops_redis_handoff import predicates, report


@pytest.fixture
def session():
    engine = create_engine("sqlite://")
    RedisOutboxEntry.__table__.create(engine)
    with Session(engine) as opened:
        yield opened
    engine.dispose()


BASE = {"id": "example", "queue_key": "example", "name": "example", "payload": "example", "delay": 0, "max_attempts": 3, "delivered": True, "job_id": "receipt"}


@pytest.mark.parametrize("metric, change", [
    ("missing_receipt", {"job_id": None}),
    ("unconfirmed_receipt", {"delivered": False}),
    ("delayed_backlog", {"delivered": False, "job_id": None, "delay": 5000}),
    ("invalid_attempt_policy", {"max_attempts": 0}),
    ("oversized_pending", {"delivered": False, "payload": "a" * 65537}),
])
def test_scope_and_classification(session, metric, change):
    baseline = RedisOutboxEntry(**BASE)
    affected = RedisOutboxEntry(**{**BASE, "id": "second", **change})
    session.add_all([baseline, affected])
    session.flush()
    query = RedisOutboxEntry.query(session)
    counts = report(query, now=100000)
    assert counts["total"] == 2
    assert counts[metric] == 1
    assert query.filter(predicates(now=100000)[metric]).get() == [affected]
    scoped = query.filter(RedisOutboxEntry.id == baseline.id)
    assert report(scoped, now=100000)[metric] == 0


def test_empty_and_bad_clock(session):
    query = RedisOutboxEntry.query(session)
    assert set(report(query, now=0).values()) == {0}
    with pytest.raises(ValueError):
        report(query, now=True)
