import pytest
from pyweb import queue_job_payload_inspection as m
from unittest.mock import patch
def options():return {"actor":"admin","authorize":lambda a,r:True}
def row():return {"id":1,"name":"mail","state":"pending","attempts":0,"available":100}

def test_inspect_jobs():
    with patch.object(m,"inspect_job",side_effect=[row(),None]):assert m.inspect_jobs(None,[1,2],**options())==[row()]

def test_job_exists():
    with patch.object(m,"inspect_job",return_value=None):assert not m.job_exists(None,1,**options())

def test_job_state():
    with patch.object(m,"inspect_job",return_value=row()):assert m.job_state(None,1,**options())=="pending"

def test_job_attempts():
    with patch.object(m,"inspect_job",return_value=row()):assert m.job_attempts(None,1,**options())==0

def test_job_ready():
    with patch.object(m,"inspect_job",return_value=row()):assert m.job_ready(None,1,now=100,**options())

def test_job_state_counts():
    with patch.object(m,"inspect_jobs",return_value=[row()]):assert m.job_state_counts(None,[1],**options())=={"pending":1}

def test_job_payload_size():
    with patch.object(m,"inspect_job",return_value={**row(),"payload":{"x":1}}):assert m.job_payload_size(None,1,**options())==7

def test_select_payload_fields():
    with patch.object(m,"inspect_job",return_value={**row(),"payload":{"x":1,"secret":"hidden"}}):assert m.select_payload_fields(None,1,["x"],**options())=={"x":1}

def test_inspect_job_report():
    with patch.object(m,"inspect_job",return_value=row()):assert m.inspect_job_report(None,1,now=90,**options())["seconds_until_available"]==10

def test_require_visible_job():
    with patch.object(m,"inspect_job",return_value=None),pytest.raises(LookupError):m.require_visible_job(None,1,**options())
