import pytest
from pyweb import queue_authorized_failed_job_retry as m
from types import SimpleNamespace
from unittest.mock import patch
def row(**kw):return SimpleNamespace(**({"id":1,"state":"failed","group_id":None,"attempts":3}|kw))

def test_validate_job_id():
    with pytest.raises(ValueError):m.validate_job_id(True)

def test_validate_retry_ids():
    with pytest.raises(ValueError):m.validate_retry_ids([1,1])

def test_retry_eligible():
    assert not m.retry_eligible(row(group_id=2))

def test_retry_preview():
    from contextlib import nullcontext
    q=SimpleNamespace(db=SimpleNamespace(transaction=lambda:nullcontext(SimpleNamespace(get=lambda *a:row()))))
    assert m.retry_preview(q,1,actor="u",authorize=lambda *a:True)["eligible"]

def test_preview_retries():
    with patch.object(m,"retry_preview",return_value={"id":1,"eligible":True}):assert len(m.preview_retries(None,[1],actor="u",authorize=None))==1

def test_eligible_retry_ids():
    assert m.eligible_retry_ids([{"id":1,"eligible":False}])==()

def test_retry_confirmed():
    with pytest.raises(PermissionError):m.retry_confirmed(None,1,actor="u",authorize=lambda *a:True,confirmation=True)

def test_retry_batch():
    with patch.object(m,"retry_failed",return_value=True):assert m.retry_batch(None,[1],actor="u",authorize=lambda *a:True,confirmed=True)==({"id":1,"retried":True},)

def test_retry_report():
    assert m.retry_report([{"id":1,"retried":False}])["skipped"]==(1,)

def test_retry_batch_report():
    with patch.object(m,"retry_batch",return_value=({"id":1,"retried":True},)):assert m.retry_batch_report(None,[1])["retried"]==(1,)
