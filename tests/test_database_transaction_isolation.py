import pytest
from sqlalchemy import text
from pyweb.database import Database
from pyweb.database_transaction_isolation import isolated_transaction

def test_isolation():
    db=Database("sqlite://")
    with isolated_transaction(db,"SERIALIZABLE") as s:
        assert s.scalar(text("SELECT 1"))==1
    with pytest.raises(ValueError):
        with isolated_transaction(db,"invalid"):pass
