import pytest
from sqlalchemy import text
from pyweb.database import Database
from pyweb.database_transaction_after_commit_hooks import AfterCommit
def test_callbacks():
    db=Database("sqlite://")
    with db.engine.begin() as c:c.execute(text("create table items (id integer)"))
    seen=[]
    manager=AfterCommit(db)
    with manager.transaction() as (s,defer):
        s.execute(text("insert into items values (1)"))
        def callback():
            with db.transaction() as read:seen.append(read.scalar(text("select count(*) from items")))
        defer(callback)
        assert not seen
    assert seen==[1]
    with pytest.raises(ValueError):
        with manager.transaction() as (s,defer):
            defer(lambda:seen.append(2))
            raise ValueError("rollback")
    assert seen==[1]
