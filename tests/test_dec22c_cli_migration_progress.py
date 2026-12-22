import json
import pytest
from pyweb.cli_migration_progress import (migration_report_names,migration_execution_report,observe_migration_execution,migration_report_duplicate_names,migration_report_expected,migration_report_require_expected,migration_report_budget,migration_report_json,migration_report_exit_code,migration_report_summary)

def test_names():
    with pytest.raises(ValueError):
        migration_report_names("single")

def test_report():
    assert migration_execution_report(["a"],rollback=True)["operation"]=="rollback"

def test_observe():
    ticks=iter([0,1])
    calls=[]
    def operation():
        calls.append(1)
        return ["a"]
    assert observe_migration_execution(operation,clock=lambda:next(ticks))["duration_ms"]==1000
    assert calls==[1]

def test_duplicates():
    assert migration_report_duplicate_names(migration_execution_report(["a","a"]))==("a",)

def test_expected():
    assert migration_report_expected(migration_execution_report(["a"]),["b"])["missing"]==("b",)

def test_require():
    with pytest.raises(ValueError):
        migration_report_require_expected(migration_execution_report(["a"]),["b"])

def test_budget():
    assert not migration_report_budget(migration_execution_report([],duration_ms=20),maximum_ms=10)["within_budget"]

def test_json():
    assert json.loads(migration_report_json(migration_execution_report(["a"])))["count"]==1

def test_exit():
    assert migration_report_exit_code(migration_execution_report(["a"]),["a"])==0

def test_summary():
    assert migration_report_summary([migration_execution_report(["a"])])["migrations"]==1
