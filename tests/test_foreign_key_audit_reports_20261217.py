import pytest
from pyweb import database_foreign_key_audit as m
from unittest.mock import patch
def report():return {"violations":[{"table":"child","rowid":1,"parent":"parent","constraint":0},{"table":"child","rowid":2,"parent":"parent","constraint":0}],"truncated":False}

def test_validate_audit_report():
    with pytest.raises(ValueError):
        m.validate_audit_report({"violations":[],"truncated":0})

def test_violation_count():
    assert m.violation_count(report())==2

def test_affected_tables():
    assert m.affected_tables(report())==("child",)

def test_parent_tables():
    assert m.parent_tables(report())==("parent",)

def test_violations_for_table():
    assert len(m.violations_for_table(report(),"child"))==2

def test_constraint_counts():
    assert m.constraint_counts(report())=={("child","parent",0):2}

def test_audit_is_clean():
    assert not m.audit_is_clean({"violations":[],"truncated":True})

def test_require_clean_foreign_keys():
    with patch.object(m,"audit_foreign_keys",return_value=report()),pytest.raises(RuntimeError):m.require_clean_foreign_keys(None)

def test_audit_summary():
    assert m.audit_summary(report())["count"]==2

def test_foreign_key_report():
    with patch.object(m,"audit_foreign_keys",return_value=report()):assert m.foreign_key_report(None)["summary"]["complete"]
