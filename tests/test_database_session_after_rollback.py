import pytest
from sqlalchemy import text
from pyweb.database import Database
from pyweb.database_session_after_rollback import after_rollback

def test_rollback():
    db=Database("sqlite://")
    calls=[]
    with pytest.raises(ValueError):
        with db.transaction() as s:
            after_rollback(s,lambda:calls.append(1))
            s.execute(text("SELECT 1"))
            raise ValueError("abort")
    assert calls==[1]
    with db.transaction() as s:after_rollback(s,lambda:calls.append(2))
    assert calls==[1]
