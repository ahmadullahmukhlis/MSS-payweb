import pytest
from pyweb import database_migration_revision_contract as m
from unittest.mock import patch

def test_validate_revisions():
    with pytest.raises(ValueError):
        m.validate_revisions([""])

def test_deployed_revisions():
    with pytest.raises(ValueError):
        m.deployed_revisions(None,limit=0)

def test_missing_revisions():
    assert m.missing_revisions(["a","b"],["a"])==("b",)

def test_unexpected_revisions():
    assert m.unexpected_revisions(["a"],["a","b"])==("b",)

def test_revision_matches():
    assert m.revision_matches(["a","b"],["b","a"])

def test_revision_changes():
    assert m.revision_changes(["a"],["b"])["added"]==("b",)

def test_revision_summary():
    assert m.revision_summary(["a"],["b"])["matches"] is False

def test_revision_report():
    with patch.object(m,"deployed_revisions",return_value=("a",)):assert m.revision_report(None,["a"])["matches"]

def test_require_revision_report():
    with pytest.raises(RuntimeError):
        m.require_revision_report(m.revision_summary(["a"],["b"]))

def test_revision_ready():
    with patch.object(m,"deployed_revisions",return_value=("b",)):assert not m.revision_ready(None,["a"])
