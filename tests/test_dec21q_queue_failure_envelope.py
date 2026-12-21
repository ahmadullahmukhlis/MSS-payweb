import pytest
from datetime import datetime,timezone,timedelta
from pyweb import queue_failure_envelope as q
T=datetime(2026,1,1,tzinfo=timezone.utc)
def row(attempt=1,job="a",t=T): return q.FailureEnvelope.capture(job,attempt,ValueError(),now=t)
def test_json(): assert q.FailureEnvelope.from_json(row().to_json())==row()
def test_from_json_invalid():
    with pytest.raises(ValueError): q.FailureEnvelope.from_json('{"job_id":"a","job_id":"b"}')
def test_age(): assert row().age_seconds(T+timedelta(seconds=3))==3
def test_window(): assert row().within_window(T,T+timedelta(seconds=1)) and not row().within_window(T,T)
def test_exhausted(): assert row(3).is_exhausted(3) and not row(1).is_exhausted(3)
def test_matches(): assert row().matches(job_id="a",error_type="ValueError") and not row().matches(job_id="b")
def test_latest(): assert q.latest_failures([row(2),row(1)])["a"].attempt==2
def test_counts(): assert q.failure_counts([row(),row(job="b")])=={"ValueError":2}
def test_exhausted_jobs(): assert q.exhausted_jobs([row(2),row(job="b")],2)==("a",)
def test_failure_window(): assert q.failure_window([row(),row(t=T+timedelta(days=2))],T,T+timedelta(days=1))==(row(),)
