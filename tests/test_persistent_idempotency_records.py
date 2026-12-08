import pytest
from pyweb.database import Database
from pyweb.persistent_idempotency_records import IdempotencyRecord,execute

def test_replay():
    db=Database("sqlite://")
    IdempotencyRecord.__table__.create(db.engine)
    with db.transaction() as s:assert execute(s,"u","k","a"*64,lambda s:{"id":1})==({"id":1},False)
    with db.transaction() as s:assert execute(s,"u","k","a"*64,lambda s:pytest.fail("replayed"))==({"id":1},True)
    with pytest.raises(ValueError):
        with db.transaction() as s:execute(s,"u","k","b"*64,lambda s:0)
