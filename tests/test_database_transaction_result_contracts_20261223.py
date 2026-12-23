
import pytest
from sqlalchemy import text
from pyweb.database import Database

@pytest.fixture
def db():
    db=Database("sqlite://")
    db.execute(text("CREATE TABLE sample (id INTEGER PRIMARY KEY, value INTEGER)"))
    db.execute_transaction([(text("INSERT INTO sample VALUES (1,10)"),{}),(text("INSERT INTO sample VALUES (2,20)"),{})])
    try:
        yield db
    finally:
        db.dispose()

def test_results(db):
    q=text("SELECT id,value FROM sample ORDER BY id")
    assert db.scalars(q)==[1,2]
    assert db.bounded_rows(q)==[{"id":1,"value":10},{"id":2,"value":20}]
    assert db.sole_row(text("SELECT value FROM sample WHERE id=1"))=={"value":10}
    assert db.sole_row_or_none(text("SELECT value FROM sample WHERE id=3")) is None
    assert db.has_rows(q)
    assert not db.has_rows(text("SELECT id FROM sample WHERE id=9"))
    with pytest.raises(ValueError):
        db.bounded_rows(q,maximum=1)
    with pytest.raises(ValueError):
        db.scalars(q,maximum=1)

def test_transaction_composition(db):
    assert db.run_sequence([lambda s:s.scalar(text("SELECT 1")),lambda s:s.scalar(text("SELECT 2"))])==(1,2)
    assert db.scalar_map({"n":(text("SELECT count(*) FROM sample"),{})})=={"n":2}
    assert db.execute_expect(text("UPDATE sample SET value=30 WHERE id=1"))==1
    with pytest.raises(ValueError):
        db.execute_expect(text("UPDATE sample SET value=0"),expected=1)
    assert db.scalar(text("SELECT value FROM sample WHERE id=1"))==30
    db.rollback_preview(lambda s:s.execute(text("DELETE FROM sample")))
    assert db.scalar(text("SELECT count(*) FROM sample"))==2
    with pytest.raises(Exception):
        db.execute_transaction([(text("DELETE FROM sample"),{}),(text("SELECT * FROM missing"),{})])
    assert db.scalar(text("SELECT count(*) FROM sample"))==2
