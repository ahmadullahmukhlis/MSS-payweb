import pytest
from sqlalchemy import text
from pyweb.database import Database
from pyweb.orm_tools import sync_call


def test_lazy_transaction_callback_rolls_back():
    db=Database("sqlite://")
    try:
        db.execute(text("CREATE TABLE records (id INTEGER)"))
        def unfinished(session):
            session.execute(text("INSERT INTO records VALUES (1)"))
            return (number for number in [1,2])
        with pytest.raises(TypeError,match="Expected completed synchronous callback"):
            db.run(unfinished)
        assert db.scalar(text("SELECT COUNT(*) FROM records"))==0
        assert db.run(lambda session:42)==42
    finally:
        db.dispose()


def test_sync_callback_rejects_lazy_generators():
    def generator():
        yield 1
    async def async_generator():
        yield 1
    for callback in (generator,async_generator):
        with pytest.raises(TypeError,match="Expected completed synchronous callback"):
            sync_call(callback)
    assert sync_call(lambda:[1,2])==[1,2]
