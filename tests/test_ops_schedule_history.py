import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from pyweb.scheduler_execution_history import ScheduleExecution
from pyweb.ops_schedule_history import predicates, report


@pytest.fixture
def session():
    engine = create_engine("sqlite://")
    ScheduleExecution.__table__.create(engine)
    with Session(engine) as opened:
        yield opened
    engine.dispose()


BASE = {"id": "example", "name": "example", "state": "completed", "started": 99900, "finished": 99910}


@pytest.mark.parametrize("metric, change", [
    ("overrun", {"state": "running", "finished": None, "started": 95000}),
    ("recent_failure", {"state": "failed"}),
    ("slow_success", {"started": 94000}),
    ("terminal_without_end", {"finished": None}),
    ("inconsistent_clock", {"finished": 9}),
])
def test_scope_and_classification(session, metric, change):
    baseline = ScheduleExecution(**BASE)
    affected = ScheduleExecution(**{**BASE, "id": "second", **change})
    session.add_all([baseline, affected])
    session.flush()
    query = ScheduleExecution.query(session)
    counts = report(query, now=100000)
    assert counts["total"] == 2
    assert counts[metric] == 1
    assert query.filter(predicates(now=100000)[metric]).get() == [affected]
    scoped = query.filter(ScheduleExecution.id == baseline.id)
    assert report(scoped, now=100000)[metric] == 0


def test_empty_and_bad_clock(session):
    query = ScheduleExecution.query(session)
    assert set(report(query, now=0).values()) == {0}
    with pytest.raises(ValueError):
        report(query, now=True)
