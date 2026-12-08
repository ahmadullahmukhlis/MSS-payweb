import pytest
from pyweb.database import Database
from pyweb.database_session_timeout_policy import set_statement_timeout

def test_timeout_validation():
    db=Database("sqlite://")
    with db.transaction() as session:
        with pytest.raises(ValueError):set_statement_timeout(session,0)
        with pytest.raises(NotImplementedError):set_statement_timeout(session,100)
