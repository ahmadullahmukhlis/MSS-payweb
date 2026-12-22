from pyweb import queue_job_payload_envelope as m
import pytest
jobs=[m.JobPayload.build('a',{'id':1}),m.JobPayload.build('b',{'id':2})]

def test_job_canonical_bytes():
    assert m.job_canonical_bytes(jobs[0])==b'{"id":1}'

def test_job_canonical_identity():
    assert len(m.job_canonical_identity(jobs[0]))==64

def test_job_manifest():
    assert m.job_manifest(jobs)[0]['bytes']==8

def test_job_manifest_digest():
    assert len(m.job_manifest_digest(jobs))==64

def test_job_manifest_verify():
    assert m.job_manifest_verify(jobs,m.job_manifest_digest(jobs))==tuple(jobs)

def test_job_canonical_unique():
    assert len(m.job_canonical_unique(jobs+jobs))==2

def test_job_handler_byte_counts():
    assert m.job_handler_byte_counts(jobs)=={'a':8,'b':8}

def test_job_handler_require_budgets():
    assert m.job_handler_require_budgets(jobs,{'a':8,'b':8})==tuple(jobs)

def test_job_manifest_dispatch():
    assert m.job_manifest_dispatch(jobs,m.job_manifest_digest(jobs),lambda k,v:k,actor=1,authorize=lambda *v:True)==('a','b')

def test_job_manifest_report():
    assert m.job_manifest_report(jobs)['count']==2
