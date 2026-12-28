import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from pyweb.event_outbox_dispatch import OutboxEvent
from pyweb.ops_event_backlog import predicates, report


@pytest.fixture
def session():
    engine = create_engine("sqlite://")
    OutboxEvent.__table__.create(engine)
    with Session(engine) as opened:
        yield opened
    engine.dispose()


BASE = {"id": 1, "name": "example", "payload": "{}", "delivered": 1}


@pytest.mark.parametrize("metric, change", [
    ("pending_before_watermark", {"delivered": 0}),
    ("oversize_pending", {"delivered": 0, "payload": "a" * 65537}),
    ("empty_envelope", {"payload": " "}),
    ("unknown_delivery_flag", {"delivered": 2}),
    ("retained_after_watermark", {"id": 3000}),
])
def test_scope_and_classification(session, metric, change):
    baseline = OutboxEvent(**BASE)
    affected = OutboxEvent(**{**BASE, "id": 2, **change})
    session.add_all([baseline, affected])
    session.flush()
    query = OutboxEvent.query(session)
    counts = report(query, now=100000)
    assert counts["total"] == 2
    assert counts[metric] == 1
    assert query.filter(predicates(now=100000)[metric]).get() == [affected]
    scoped = query.filter(OutboxEvent.id == baseline.id)
    assert report(scoped, now=100000)[metric] == 0


def test_empty_and_bad_clock(session):
    query = OutboxEvent.query(session)
    assert set(report(query, now=0).values()) == {0}
    with pytest.raises(ValueError):
        report(query, now=True)
