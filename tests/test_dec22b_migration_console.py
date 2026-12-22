import json,pytest
from pyweb.migration_console import *
def test_category():assert migration_error_category(ValueError("secret"))=="migration_error"
def test_report():assert "secret" not in migration_error_report(ValueError("secret"))["message"]
def test_inventory():
    with pytest.raises(ValueError):migration_name_inventory(["bad\nname"])
def test_execution():assert migration_execution_summary(["a.py"])["count"]==1
def test_pending():assert migration_pending_summary(["a","b"],["a"])["pending"]==("b",)
def test_current():
    with pytest.raises(RuntimeError):migration_require_current(["a"],[])
def test_json():assert json.loads(migration_execution_json([]))["status"]=="up_to_date"
def test_error_json():assert json.loads(migration_failure_json(ValueError()))["category"]=="migration_error"
def test_exit():assert migration_exit_status(error=ValueError())["exit_code"]==1
def test_output():assert "Applied a.py" in migration_console_output(applied=["a.py"])
