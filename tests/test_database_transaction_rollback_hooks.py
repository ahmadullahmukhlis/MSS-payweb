import pytest
from pyweb.database import Database
from pyweb.database_transaction_rollback_hooks import OnRollback
def test_rollback():
    manager=OnRollback(Database("sqlite://"))
    seen=[]
    with manager.transaction() as (_,defer):defer(lambda:seen.append("committed"))
    assert seen==[]
    with pytest.raises(ValueError):
        with manager.transaction() as (_,defer):
            defer(lambda:seen.append("first"))
            defer(lambda:seen.append("second"))
            raise ValueError("rollback")
    assert seen==["second","first"]
