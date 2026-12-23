import pytest
from pyweb import cli_recovery_drill as m
@pytest.fixture
def report():return {'backend':'sqlite','bundle_authenticated':True,'restore_integrity_verified':True,'table_count':3,'foreign_key_violations':0,'passed':True,'elapsed_seconds':1.2,'application_recovery_verified':False}

def test_validate_drill_report(report):
    assert m.validate_drill_report(report)==report

def test_drill_policy(report):
    assert m.drill_policy()['minimum_tables']==1

def test_drill_failures(report):
    assert m.drill_failures(report,maximum_seconds=1)==('duration',)

def test_drill_gate_report(report):
    assert m.drill_gate_report(report)['application_verified'] is False

def test_require_drill_gate(report):
    with pytest.raises(RuntimeError):m.require_drill_gate(report,minimum_tables=4)

def test_drill_compare(report):
    assert m.drill_compare(report,{**report,'table_count':4})['table_delta']==1

def test_drill_report_digest(report):
    assert len(m.drill_report_digest(report))==64

def test_drill_evidence_document(report):
    assert m.drill_evidence_document(report)['report']==report

def test_verify_drill_evidence(report):
    assert m.verify_drill_evidence(m.drill_evidence_document(report))==report

def test_run_gated_drill(report):
    with pytest.raises(ValueError):m.run_gated_drill(None,None,None,maximum_seconds=0)
