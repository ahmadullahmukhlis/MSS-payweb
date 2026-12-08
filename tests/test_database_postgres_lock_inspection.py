import pytest
from pyweb.database import Database
from pyweb.database_postgres_lock_inspection import blocked_transactions

def test_guards():
    db=Database("sqlite://")
    with pytest.raises(ValueError):blocked_transactions(db,limit=0)
    with pytest.raises(NotImplementedError):blocked_transactions(db)
