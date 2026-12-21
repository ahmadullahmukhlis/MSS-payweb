import pytest
from datetime import datetime,timezone,timedelta
from pyweb import queue_failure_envelope as f
T=datetime(2026,1,1,tzinfo=timezone.utc);A=f.FailureEnvelope("a",1,"ValueError",T);B=f.FailureEnvelope("a",2,"ValueError",T+timedelta(seconds=1))
def test_history(): assert f.failure_history([B,A])=={"a":(A,B)}
def test_docs(): assert f.failure_documents([A])==(A.as_dict(),)
def test_load(): assert f.failure_from_documents([A.as_dict()])==(A,)
def test_counts(): assert f.failure_attempt_counts([A,B,A])=={"a":2}
def test_candidates(): assert f.failure_retry_candidates([A],2)==("a",)
def test_schedule(): assert f.failure_retry_schedule([A],2,T)["a"]==T+timedelta(seconds=1)
def test_error(): assert f.failure_by_error([A],"ValueError")==(A,)
def test_report(): assert f.failure_report([A,B],2)["exhausted"]==("a",)
def test_age(): assert f.failure_age_report([A],T)=={"a":0}
def test_authorized():
    with pytest.raises(PermissionError): f.failure_retry_authorized([A],2,actor=1,authorize=lambda *a:False)
