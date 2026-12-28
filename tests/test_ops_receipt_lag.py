import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from pyweb.durable_notification_receipts import DeliveryReceipt
from pyweb.ops_receipt_lag import predicates, report


@pytest.fixture
def session():
    engine = create_engine("sqlite://")
    DeliveryReceipt.__table__.create(engine)
    with Session(engine) as opened:
        yield opened
    engine.dispose()


BASE = {"id": "example", "channel": "example", "status": "delivered", "updated": 99990}


@pytest.mark.parametrize("metric, change", [
    ("not_submitted", {"status": "pending", "updated": 90000}),
    ("awaiting_confirmation", {"status": "accepted", "updated": 90000}),
    ("recent_failure", {"status": "failed"}),
    ("expired_success", {"updated": 100}),
    ("clock_or_state_error", {"updated": 100001}),
])
def test_scope_and_classification(session, metric, change):
    baseline = DeliveryReceipt(**BASE)
    affected = DeliveryReceipt(**{**BASE, "id": "second", **change})
    session.add_all([baseline, affected])
    session.flush()
    query = DeliveryReceipt.query(session)
    counts = report(query, now=100000)
    assert counts["total"] == 2
    assert counts[metric] == 1
    assert query.filter(predicates(now=100000)[metric]).get() == [affected]
    scoped = query.filter(DeliveryReceipt.id == baseline.id)
    assert report(scoped, now=100000)[metric] == 0


def test_empty_and_bad_clock(session):
    query = DeliveryReceipt.query(session)
    assert set(report(query, now=0).values()) == {0}
    with pytest.raises(ValueError):
        report(query, now=True)
