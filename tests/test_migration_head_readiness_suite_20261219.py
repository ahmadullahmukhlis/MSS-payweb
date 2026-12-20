import pytest
from pyweb import database_migration_version_gate as m
from types import SimpleNamespace
from unittest.mock import patch
def status(ready=True):return {"ready":ready,"missing":[] if ready else ["a"],"unexpected":[]}

def test_validate_revisions():
    with pytest.raises(ValueError):m.validate_revisions("abc")

def test_current_revisions():
    from sqlalchemy import create_engine
    assert m.current_revisions(SimpleNamespace(engine=create_engine("sqlite://")))==()

def test_compare_revisions():
    assert m.compare_revisions(["a"],["b"])=={"ready":False,"missing":["a"],"unexpected":["b"]}

def test_checked_revision_status():
    with patch.object(m,"current_revisions",return_value=("a",)):assert m.checked_revision_status(None,["a"])["ready"]

def test_revision_changes():
    assert m.revision_changes(["a"],["b"])["removed"]==("a",)

def test_validate_targets():
    with pytest.raises(ValueError):m.validate_targets({})

def test_fleet_status():
    with patch.object(m,"checked_revision_status",return_value=status()):assert m.fleet_status({"a":(None,["a"])})["a"]["ready"]

def test_unready_targets():
    assert m.unready_targets({"a":status(False)})==("a",)

def test_fleet_report():
    with patch.object(m,"checked_revision_status",return_value=status(False)):assert not m.fleet_report({"a":(None,["a"])})["ready"]

def test_require_fleet_ready():
    with patch.object(m,"checked_revision_status",return_value=status(False)):
        with pytest.raises(RuntimeError):m.require_fleet_ready({"a":(None,["a"])})
