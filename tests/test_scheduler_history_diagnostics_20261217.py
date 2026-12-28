import pytest
from pyweb import scheduler_execution_history as m
from unittest.mock import patch
def history():return m.ScheduleHistory(None,clock=lambda:100)
def rows():return [{"id":"a","state":"completed","started":10,"finished":20},{"id":"b","state":"failed","started":30,"finished":35},{"id":"c","state":"running","started":50,"finished":None}]

def test_recent_by_state():
    with pytest.raises(ValueError):
        history().recent_by_state("job","unknown")

def test_latest():
    h=history()
    with patch.object(h,"recent",return_value=rows()[:1]):assert h.latest("job")["id"]=="a"

def test_state_counts():
    h=history()
    with patch.object(h,"recent",return_value=rows()):assert h.state_counts("job")["failed"]==1

def test_durations():
    h=history()
    with patch.object(h,"recent",return_value=rows()):assert h.durations("job")== (10,5)

def test_success_ratio():
    h=history()
    with patch.object(h,"recent",return_value=rows()):assert h.success_ratio("job")==.5

@pytest.fixture
def persisted_history():
    from pyweb.database import Database
    db=Database("sqlite://")
    m.ScheduleExecution.__table__.create(db.engine)
    try:
        with db.transaction() as session:
            for row in rows():
                session.add(m.ScheduleExecution(name="job",**row))
            for identity,name,state,started,finished in (
                ("boundary","job","running",60,None),
                ("fresh","job","running",61,None),
                ("older","job","running",5,None),
                ("other","other-job","running",1,None),
                ("failed","job","failed",1,2),
            ):
                session.add(m.ScheduleExecution(id=identity,name=name,state=state,
                                                started=started,finished=finished))
        yield m.ScheduleHistory(db,clock=lambda:100)
    finally:
        db.dispose()

def test_stale_running(persisted_history):
    h=persisted_history
    result=h.stale_running("job",age_seconds=40)
    assert tuple(r["id"] for r in result)==("boundary","c","older")
    assert result[1]==rows()[2]
    assert all(r["state"]=="running" and r["finished"] is None for r in result)

def test_stale_running_filters_before_limit(persisted_history):
    h=persisted_history
    assert tuple(r["id"] for r in h.stale_running("job",age_seconds=40,limit=1))==("boundary",)
    assert h.stale_running("job",age_seconds=101)==()
    assert h.stale_running("missing",age_seconds=40)==()
    for age in (-1,True,1.5):
        with pytest.raises(ValueError):h.stale_running("job",age_seconds=age)
    with pytest.raises(ValueError):h.stale_running("job",age_seconds=40,limit=0)

def test_recent_failures():
    h=history()
    with patch.object(h,"recent_by_state",return_value=rows()[1:2]) as p:assert h.recent_failures("job")[0]["id"]=="b";p.assert_called_once_with("job","failed",limit=50)

def test_history_report():
    h=history()
    with patch.object(h,"recent",return_value=rows()):assert h.history_report("job")["mean_duration"]==7.5

def test_last_completed():
    h=history()
    with patch.object(h,"recent_by_state",return_value=[]):assert h.last_completed("job") is None

def test_history_names():
    with pytest.raises(ValueError):
        history().history_names(limit=0)
