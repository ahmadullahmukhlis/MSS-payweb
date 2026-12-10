import pytest
from pyweb.database import Database
from pyweb.database_transaction_isolation_probe import isolation_level,require_isolation
def test_isolation():
    db=Database("sqlite://")
    assert require_isolation(db,[isolation_level(db)])==isolation_level(db)
    with pytest.raises(RuntimeError):require_isolation(db,[])
