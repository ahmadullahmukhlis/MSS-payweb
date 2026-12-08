import pytest
from pyweb.database import Database
from pyweb.database_transaction_lock_timeout import lock_timeout

def test_guard():
    with Database("sqlite://").transaction() as session:
        with pytest.raises(ValueError):lock_timeout(session,0)
        with pytest.raises(NotImplementedError):lock_timeout(session,100)
