import pytest
from pyweb import ai_vector_collection_dimension_audit as m
from unittest.mock import patch
def report():return {"checked":3,"invalid":["b"],"truncated":False}

def test_validate_audit():
    with pytest.raises(ValueError):
        m.validate_audit({"checked":0,"invalid":["x"],"truncated":False})

def test_valid_count():
    assert m.valid_count(report())==2

def test_invalid_count():
    assert m.invalid_count(report())==1

def test_invalid_ratio():
    assert m.invalid_ratio(report())==1/3

def test_audit_clean():
    assert not m.audit_clean({"checked":1,"invalid":[],"truncated":True})

def test_require_clean_audit():
    with pytest.raises(ValueError):
        m.require_clean_audit(report())

def test_audit_summary():
    assert m.audit_summary(report())["valid"]==2

def test_audit_index_report():
    with patch.object(m,"audit_vectors",return_value=report()):assert m.audit_index_report(None)["invalid_keys"]==("b",)

def test_audit_changes():
    assert m.audit_changes(report(),{"checked":3,"invalid":["c"],"truncated":False})["newly_flagged"]==("c",)

def test_require_invalid_budget():
    with pytest.raises(ValueError):
        m.require_invalid_budget(report(),0)
