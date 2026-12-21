import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.testing_database_assertions import DatabaseAssertions
class Row(Model):
    __tablename__='dec21c_database_assertion_rows'
    id:Mapped[int]=mapped_column(primary_key=True)
    category:Mapped[str]
    amount:Mapped[int]
    deleted_at:Mapped[str|None]
@pytest.fixture
def assertions():
    db=Database('sqlite://')
    Row.__table__.create(db.engine)
    with db.transaction() as session:
        session.add_all([Row(id=1,category='a',amount=10),Row(id=2,category='a',amount=20,deleted_at='2026-01-01')])
        session.flush()
        yield DatabaseAssertions(session,Row)
    db.engine.dispose()
def test_has(assertions): assertions.assert_has({'id':1})
def test_missing(assertions): assertions.assert_missing({'id':3})
def test_count(assertions): assertions.assert_count(2)
def test_empty(assertions):
    with pytest.raises(AssertionError): assertions.assert_empty()
def test_not_empty(assertions): assertions.assert_not_empty()
def test_soft_deleted(assertions): assertions.assert_soft_deleted({'id':2})
def test_not_soft_deleted(assertions): assertions.assert_not_soft_deleted({'id':1})
def test_distinct_count(assertions): assertions.assert_distinct_count('category',1)
def test_sum(assertions): assertions.assert_sum('amount',30)
def test_value(assertions): assertions.assert_value('amount',10,{'id':1})
