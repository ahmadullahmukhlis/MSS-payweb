import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from pyweb.watchers import WatcherEntry
from pyweb.ops_watcher_signals import predicates, report


@pytest.fixture
def session():
    engine = create_engine("sqlite://")
    WatcherEntry.__table__.create(engine)
    with Session(engine) as opened:
        yield opened
    engine.dispose()


BASE = {"id": 1, "correlation": "example", "kind": "query", "action": "example", "outcome": "ok", "duration_ms": 5, "slow": False, "count": 1, "recorded": 99990}


@pytest.mark.parametrize("metric, change", [
    ("failed_queries", {"outcome": "error"}),
    ("slow_queries", {"slow": True}),
    ("large_model_operations", {"kind": "model", "count": 200}),
    ("critical_logs", {"kind": "log", "action": "critical"}),
    ("uncategorized_latency", {"duration_ms": 3000}),
])
def test_scope_and_classification(session, metric, change):
    baseline = WatcherEntry(**BASE)
    affected = WatcherEntry(**{**BASE, "id": 2, **change})
    session.add_all([baseline, affected])
    session.flush()
    query = WatcherEntry.query(session)
    counts = report(query, now=100000)
    assert counts["total"] == 2
    assert counts[metric] == 1
    assert query.filter(predicates(now=100000)[metric]).get() == [affected]
    scoped = query.filter(WatcherEntry.id == baseline.id)
    assert report(scoped, now=100000)[metric] == 0


def test_empty_and_bad_clock(session):
    query = WatcherEntry.query(session)
    assert set(report(query, now=0).values()) == {0}
    with pytest.raises(ValueError):
        report(query, now=True)
