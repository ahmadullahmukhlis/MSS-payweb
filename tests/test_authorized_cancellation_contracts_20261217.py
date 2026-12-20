import pytest
import json
from pyweb import queue_job_cancellation as m
from unittest.mock import patch
from types import SimpleNamespace
from contextlib import nullcontext
def queue(row):
    return SimpleNamespace(db=SimpleNamespace(transaction=lambda:nullcontext(SimpleNamespace(get=lambda *args:row))))
def job():return SimpleNamespace(id=1,state="pending",group_id=None)
def auth():return {"actor":"operator","authorize":lambda a,r:True}

def test_validate_job_ids():
    with pytest.raises(ValueError):
        m.validate_job_ids([1,1])

def test_cancellation_preview():
    assert m.cancellation_preview(queue(job()),1,**auth())=={"id":1,"eligible":True}

def test_preview_cancellations():
    assert m.preview_cancellations(queue(None),[1],**auth())==()

def test_eligible_ids():
    assert m.eligible_ids([{"id":1,"eligible":True},{"id":2,"eligible":False}])==(1,)

def test_cancel_confirmed():
    with pytest.raises(PermissionError):
        m.cancel_confirmed(None,1,**auth())

def test_cancel_many():
    with patch.object(m,"cancel_confirmed",side_effect=[True,False]):assert m.cancel_many(None,[1,2],confirmed=True,**auth())=={1:True,2:False}

def test_cancelled_ids():
    assert m.cancelled_ids({1:True,2:False})==(1,)

def test_uncancelled_ids():
    assert m.uncancelled_ids({1:True,2:False})==(2,)

def test_cancellation_report():
    assert m.cancellation_report({1:True,2:False})["selected"]==2

def test_cancel_many_report():
    with patch.object(m,"cancel_many",return_value={1:True}):assert m.cancel_many_report(None,[1],confirmed=True,**auth())["cancelled"]==(1,)
