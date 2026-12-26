import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pyweb.database import Database, Model
from pyweb.watchers import WatcherEntry
from pyweb.pulse_watcher_comparison import PulseComparison, Threshold


@pytest.fixture
def db():
    db = Database("sqlite://")
    Model.metadata.create_all(db.engine, tables=[WatcherEntry.__table__])
    with db.transaction() as session:
        for stamp, duration, outcome, slow, kind, action in [
            (100, 10, "ok", False, "query", "execute"),
            (120, 20, "ok", False, "query", "execute"),
            (180, 100, "error", True, "query", "execute"),
            (200, 50, "ok", False, "query", "execute"),
            (240, 999, "error", True, "query", "execute"),
            (200, 50, "ok", False, "private", "secret"),
        ]:
            session.add(WatcherEntry(correlation="a"*32, kind=kind, action=action,
                outcome=outcome, slow=slow, duration_ms=duration, count=2, recorded=stamp))
    yield db
    db.dispose()


def report(db, rules=()):
    return PulseComparison(db, rules).compare(minutes=1, kinds=["query"], now=250)


def test_complete_windows(db):
    result = report(db)
    assert result["current"] == {"start": 180, "end": 240}
    assert result["previous"] == {"start": 120, "end": 180}


def test_boundary_and_counts(db):
    row = report(db)["comparisons"][0]
    assert row["current"]["observations"] == 2
    assert row["previous"]["observations"] == 1
    assert row["delta"]["operations"] == 2


def test_rates(db):
    row = report(db)["comparisons"][0]
    assert row["current"]["error_rate"] == 0.5
    assert row["delta"]["slow_rate"] == 0.5


def test_duration_delta(db):
    assert report(db)["comparisons"][0]["delta"]["mean_ms"] == 55


def test_empty_rates(db):
    row = PulseComparison(db).compare(minutes=1, kinds=["mail"], now=250)["comparisons"][0]
    assert row["current"]["error_rate"] is None
    assert row["delta"]["mean_ms"] is None


def test_threshold_breached(db):
    assert report(db, [Threshold("query", "execute", "error_rate", 0.5)])["thresholds"][0]["state"] == "breached"


def test_threshold_minimum_sample(db):
    assert report(db, [Threshold("query", "execute", "error_rate", 0.5, 3)])["thresholds"][0]["state"] == "insufficient-data"


def test_unknown_kind(db):
    with pytest.raises(ValueError):
        PulseComparison(db).compare(kinds=["private"])


def test_rule_validation():
    with pytest.raises(ValueError):
        Threshold("query", "execute", "error_rate", 2)


def test_http(db):
    app = FastAPI()
    app.include_router(PulseComparison(db).router(lambda: "actor", lambda a, op: False))
    assert TestClient(app).get("/pulse/watcher-comparison").status_code == 403
