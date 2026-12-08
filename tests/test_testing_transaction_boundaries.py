import pytest
from sqlalchemy.orm import Mapped,mapped_column
from pyweb.database import Database,Model
from pyweb.testing_transaction_boundaries import isolated_session,assert_no_changes

class BoundaryRow(Model):
    __tablename__="test_boundary_rows"
    id:Mapped[int]=mapped_column(primary_key=True)

def test_rollback():
    db=Database("sqlite://")
    BoundaryRow.__table__.create(db.engine)
    with isolated_session(db) as s:
        s.add(BoundaryRow(id=1))
        s.flush()
        assert s.get(BoundaryRow,1) is not None
    with db.transaction() as s:assert s.get(BoundaryRow,1) is None

def test_count():
    db=Database("sqlite://")
    BoundaryRow.__table__.create(db.engine)
    assert_no_changes(db,BoundaryRow,lambda:None)
    def insert():
        with db.transaction() as s:s.add(BoundaryRow(id=2))
    with pytest.raises(AssertionError):assert_no_changes(db,BoundaryRow,insert)
