import pytest
from pyweb import queue_job_payload_envelope as m
a=m.JobPayload.build('mail',{'id':1})
b=m.JobPayload.build('mail',{'id':2})

def test_job_envelope_inventory():
    assert m.job_envelope_inventory([a,b])==(a,b)

def test_job_envelope_identity():
    assert m.job_envelope_identity(a)!=m.job_envelope_identity(b)

def test_job_envelope_unique():
    assert m.job_envelope_unique([a,a,b])==(a,b)

def test_job_envelope_report():
    assert m.job_envelope_report([a,b])['handlers']=={'mail':2}

def test_job_envelope_require_handlers():
    assert m.job_envelope_require_handlers([a],['mail'])==(a,)

def test_job_envelope_group():
    assert m.job_envelope_group([a,b])=={'mail':(a,b)}

def test_job_envelope_documents():
    assert m.job_envelope_documents([a])==({'name':'mail','payload':{'id':1}},)

def test_job_envelope_from_documents():
    assert m.job_envelope_from_documents(m.job_envelope_documents([a]))==(a,)

def test_job_envelope_require_fields():
    assert m.job_envelope_require_fields([a],['id'])==(a,)

def test_job_envelope_authorized():
    assert m.job_envelope_authorized([a],actor=1,authorize=lambda *args:True)==(a,)

def test_invalid_handler():
    with pytest.raises(ValueError): m.job_envelope_require_handlers([a],['other'])
