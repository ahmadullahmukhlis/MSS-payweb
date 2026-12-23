from pyweb.database_postgres_lock_inspection import *
from types import SimpleNamespace
ROWS=[{"pid":10,"blockers":2,"wait_event_type":"Lock","wait_event":"transactionid"}]
def denied_test():
    import pytest
    with pytest.raises(PermissionError): authorized_lock_report(None,actor="u",authorize=lambda a:False)
    return True

def test_lock_inspection_rows():
    assert lock_inspection_rows(ROWS)==tuple(ROWS)

def test_lock_inspection_summary():
    assert lock_inspection_summary(ROWS)["blocked"]==1

def test_lock_wait_types():
    assert lock_wait_types(ROWS)=={"Lock":1}

def test_lock_wait_events():
    assert lock_wait_events(ROWS)=={"transactionid":1}

def test_lock_inspection_rank():
    assert lock_inspection_rank(ROWS)[0]["pid"]==10

def test_lock_inspection_changes():
    assert lock_inspection_changes([],ROWS)["new"]==(10,)

def test_lock_inspection_gate():
    assert not lock_inspection_gate(ROWS)["ready"]

def test_require_lock_health():
    assert require_lock_health([],max_blocked=0)["ready"]

def test_authorized_lock_report():
    assert denied_test()

def test_lock_inspection_supported():
    assert lock_inspection_supported(SimpleNamespace(engine=SimpleNamespace(dialect=SimpleNamespace(name="postgresql"))))
